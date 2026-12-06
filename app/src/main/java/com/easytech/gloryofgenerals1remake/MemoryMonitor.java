package com.easytech.gloryofgenerals1remake;

import android.app.ActivityManager;
import android.app.ApplicationExitInfo;
import android.content.Context;
import android.os.*;
import org.json.*;
import java.io.*;
import java.nio.charset.StandardCharsets;

/** All expensive sampling and disk writes are off the UI/JS bridge threads. */
final class MemoryMonitor {
    interface Listener { void onSnapshot(String json,String pressure,boolean sendPressure); }
    private final Context context; private final ActivityManager am; private final Listener listener;
    private final HandlerThread thread=new HandlerThread("WC2-memory",android.os.Process.THREAD_PRIORITY_BACKGROUND);
    private final Handler worker;
    private final ActivityManager.MemoryInfo system=new ActivityManager.MemoryInfo();
    private final File log,oldLog;
    private volatile String snapshot="{}";
    private volatile boolean background=false,closed=false;
    private long pssAt=0,logAt=0,notifyAt=0,signalUntil=0;
    private int signal=0; private long pss=-1,rss=-1,graphics=-1; private String pressure="normal";
    MemoryMonitor(Context c,Listener l){context=c.getApplicationContext();am=(ActivityManager)context.getSystemService(Context.ACTIVITY_SERVICE);listener=l;
        File dir=new File(context.getFilesDir(),"memory-diagnostics");dir.mkdirs();log=new File(dir,"memory.jsonl");oldLog=new File(dir,"memory.previous.jsonl");
        thread.start();worker=new Handler(thread.getLooper());worker.post(()->{recordExitReasons();sample();});
    }
    String latest(){return snapshot;}
    private final Runnable tick=()->sample();
    void setBackground(boolean b){background=b;requestSample();}
    void trim(int level){if(closed)return;worker.post(()->{signal=level;signalUntil=SystemClock.elapsedRealtime()+30000;sample();});}
    void requestSample(){if(!closed)worker.post(()->sample());}
    void event(String name,String detail){if(!closed)worker.post(()->{try{append(new JSONObject().put("time",System.currentTimeMillis()).put("event",name).put("detail",detail));}catch(JSONException ignored){}});}
    private void sample(){
        if(closed)return;worker.removeCallbacks(tick);
        try{
            long now=SystemClock.elapsedRealtime();am.getMemoryInfo(system);
            if(pssAt==0||now-pssAt>=10000){
                pssAt=now;Debug.MemoryInfo mi=new Debug.MemoryInfo();Debug.getMemoryInfo(mi);
                pss=mi.getTotalPss()*1024L;
                graphics=-1;try{String g=mi.getMemoryStat("summary.graphics");if(g!=null)graphics=Long.parseLong(g)*1024L;}catch(Exception ignored){}
                rss=-1;try{String r=mi.getMemoryStat("summary.total-rss");if(r!=null)rss=Long.parseLong(r)*1024L;}catch(Exception ignored){}
            }
            double availableFraction=system.totalMem>0?(double)system.availMem/system.totalMem:1.0;
            int activeSignal=now<signalUntil?signal:0;
            boolean severe=activeSignal==15||activeSignal>=60;
            boolean critical=system.lowMemory||system.availMem<=system.threshold||availableFraction<=.10||severe;
            boolean warning=availableFraction<=.15||system.availMem<=system.threshold*1.5||activeSignal==10||activeSignal>=40;
            if(pressure.equals("critical") && !critical && (availableFraction<.13||system.availMem<system.threshold*1.25))critical=true;
            String next=critical?"critical":warning?"warning":"normal";
            boolean changed=!next.equals(pressure);pressure=next;
            Runtime rt=Runtime.getRuntime();
            JSONObject j=new JSONObject().put("schema",1).put("time",System.currentTimeMillis()).put("elapsedMs",now)
                .put("totalRamBytes",system.totalMem).put("availableRamBytes",system.availMem).put("lowMemoryThresholdBytes",system.threshold)
                .put("systemLowMemory",system.lowMemory).put("systemAvailableFraction",availableFraction)
                .put("appPssBytes",pss>=0?pss:JSONObject.NULL).put("appRssBytes",rss>=0?rss:JSONObject.NULL)
                .put("appGraphicsBytes",graphics>=0?graphics:JSONObject.NULL).put("processSampleAgeMs",Math.max(0,now-pssAt))
                .put("javaHeapUsedBytes",rt.totalMemory()-rt.freeMemory()).put("javaHeapMaxBytes",rt.maxMemory())
                .put("nativeHeapAllocatedBytes",Debug.getNativeHeapAllocatedSize())
                .put("gpuPhysicalBytes",JSONObject.NULL).put("webViewRendererBytes",JSONObject.NULL)
                .put("background",background).put("trimLevel",activeSignal).put("pressure",pressure);
            snapshot=j.toString();
            boolean send=changed||(!pressure.equals("normal")&&(notifyAt==0||now-notifyAt>=10000));
            if(send)notifyAt=now;
            if(changed||logAt==0||now-logAt>=10000){append(j);logAt=now;}
            listener.onSnapshot(snapshot,pressure,send);
        }catch(Exception e){android.util.Log.w("WC2-memory","sample failed",e);}
        if(!closed)worker.postDelayed(tick,background?5000:pressure.equals("critical")?1000:2000);
    }
    private void recordExitReasons(){
        if(Build.VERSION.SDK_INT<30)return;
        try{
            long last=context.getSharedPreferences("wc2_memory_monitor",0).getLong("exitTime",0),max=last;
            for(ApplicationExitInfo x:am.getHistoricalProcessExitReasons(null,0,12)){
                if(x.getTimestamp()<=last)continue;
                append(new JSONObject().put("event","previous-process-exit").put("time",x.getTimestamp()).put("pid",x.getPid())
                    .put("process",x.getProcessName()).put("reason",x.getReason()).put("status",x.getStatus())
                    .put("description",x.getDescription()).put("pssBytes",x.getPss()*1024L).put("rssBytes",x.getRss()*1024L));
                max=Math.max(max,x.getTimestamp());
            }
            context.getSharedPreferences("wc2_memory_monitor",0).edit().putLong("exitTime",max).apply();
        }catch(Exception e){android.util.Log.w("WC2-memory","exit history unavailable",e);}
    }
    private void append(JSONObject j){
        try{
            if(log.length()>=256*1024){if(oldLog.exists())oldLog.delete();if(!log.renameTo(oldLog)){try(FileOutputStream clear=new FileOutputStream(log,false)){} }}
            try(FileOutputStream out=new FileOutputStream(log,true)){out.write((j.toString()+"\n").getBytes(StandardCharsets.UTF_8));}
        }catch(IOException e){android.util.Log.w("WC2-memory","log write failed",e);}
    }
    void exportTo(android.net.Uri uri,Runnable done){if(closed)return;worker.post(()->{
        try(OutputStream out=context.getContentResolver().openOutputStream(uri,"w")){
            if(out==null)throw new IOException("Cannot open output");
            for(File f:new File[]{oldLog,log})if(f.isFile())try(InputStream in=new FileInputStream(f)){byte[] buf=new byte[8192];int n;while((n=in.read(buf))!=-1)out.write(buf,0,n);}
            if(done!=null)done.run();
        }catch(IOException e){android.util.Log.w("WC2-memory","export failed",e);}
    });}
    void close(){closed=true;worker.removeCallbacksAndMessages(null);thread.quitSafely();}
}
