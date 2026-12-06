package com.easytech.gloryofgenerals1remake;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Intent;
import android.content.res.AssetManager;
import android.graphics.Color;
import android.net.Uri;
import android.os.Bundle;
import android.util.Base64;
import android.view.View;
import android.view.WindowManager;
import android.webkit.*;
import android.widget.Toast;
import java.io.*;

public final class MainActivity extends Activity {
    private static final String URL="http://localhost:8080/";
    private static final int EXPORT_REQUEST=201;
    private WebView web;
    private LocalWebServer server;
    private MemoryMonitor monitor;
    private boolean pageReady=false, destroyed=false;
    private boolean paused=false;
    @Override public void onCreate(Bundle saved){
        super.onCreate(saved);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON|WindowManager.LayoutParams.FLAG_FULLSCREEN);
        immersive();
        monitor=new MemoryMonitor(this,(json,pressure,send)->{
            if(send)runOnUiThread(()->deliverPressure(pressure));
        });
        try{server=new LocalWebServer(getAssets());server.start(5000,false);}
        catch(IOException ex){monitor.event("localhost-start-failed",ex.toString());new AlertDialog.Builder(this).setMessage("无法启动本地资源服务（8080）："+ex.getMessage()).setPositiveButton("退出",(d,w)->finish()).setCancelable(false).show();return;}
        web=new WebView(this);web.setBackgroundColor(Color.BLACK);
        WebSettings s=web.getSettings();
        s.setJavaScriptEnabled(true);s.setDomStorageEnabled(true);s.setDatabaseEnabled(true);
        s.setAllowFileAccess(false);s.setAllowContentAccess(false);s.setAllowFileAccessFromFileURLs(false);s.setAllowUniversalAccessFromFileURLs(false);
        s.setSupportMultipleWindows(false);s.setJavaScriptCanOpenWindowsAutomatically(false);s.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        s.setCacheMode(WebSettings.LOAD_DEFAULT);s.setLoadWithOverviewMode(true);s.setUseWideViewPort(true);s.setMediaPlaybackRequiresUserGesture(false);
        web.setOverScrollMode(View.OVER_SCROLL_NEVER);web.setHorizontalScrollBarEnabled(false);web.setVerticalScrollBarEnabled(false);
        web.setRendererPriorityPolicy(WebView.RENDERER_PRIORITY_IMPORTANT,true);
        web.addJavascriptInterface(new LegacyBridge(),"bridge");
        web.addJavascriptInterface(new NativeBridge(),"WC2Android");
        web.setWebChromeClient(new WebChromeClient());
        web.setWebViewClient(new WebViewClient(){
            @Override public boolean shouldOverrideUrlLoading(WebView v,WebResourceRequest r){return !local(r.getUrl());}
            @Override public boolean shouldOverrideUrlLoading(WebView v,String u){return !local(Uri.parse(u));}
            @Override public WebResourceResponse shouldInterceptRequest(WebView v,WebResourceRequest r){
                Uri u=r.getUrl();String scheme=u.getScheme();
                if(("http".equals(scheme)||"https".equals(scheme))&&!local(u))return new WebResourceResponse("text/plain","UTF-8",403,"Forbidden",java.util.Collections.emptyMap(),new ByteArrayInputStream(new byte[0]));
                return null;
            }
            @Override public void onPageStarted(WebView v,String u,android.graphics.Bitmap icon){pageReady=false;}
            @Override public void onPageFinished(WebView v,String u){
                if(v!=web||destroyed||!local(Uri.parse(u)))return;
                pageReady=true;publishLatest();immersive();
            }
            @Override public boolean onRenderProcessGone(WebView v,RenderProcessGoneDetail detail){
                monitor.event("webview-renderer-gone","didCrash="+detail.didCrash()+",priority="+detail.rendererPriorityAtExit());
                pageReady=false;
                if(v==web){web=null;setContentView(new View(MainActivity.this));}
                v.destroy();
                showRendererGoneDialog();
                return true;
            }
        });
        setContentView(web);web.loadUrl(URL);
    }
    private void showRendererGoneDialog(){
        if(destroyed||isFinishing())return;
        new AlertDialog.Builder(this).setTitle("游戏渲染进程已退出")
            .setMessage("已记录退出信息。可导出诊断日志，或重新启动游戏并检查恢复存档。")
            .setNeutralButton("导出日志",(d,w)->exportDiagnostics())
            .setPositiveButton("重新启动",(d,w)->recreate())
            .setNegativeButton("退出",(d,w)->finish()).setCancelable(false).show();
    }
    private static boolean local(Uri u){return u!=null&&"http".equals(u.getScheme())&&"localhost".equalsIgnoreCase(u.getHost())&&u.getPort()==8080&&u.getUserInfo()==null;}
    private void immersive(){getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_FULLSCREEN|View.SYSTEM_UI_FLAG_HIDE_NAVIGATION|View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY|View.SYSTEM_UI_FLAG_LAYOUT_STABLE|View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN|View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION);}
    @Override public void onWindowFocusChanged(boolean focus){super.onWindowFocusChanged(focus);if(focus)immersive();}
    private void js(String code){if(!destroyed&&pageReady&&web!=null)web.evaluateJavascript(code,null);}
    private void publishLatest(){
        if(monitor==null)return;
        try{String p=new org.json.JSONObject(monitor.latest()).optString("pressure","normal");deliverPressure(p);}catch(org.json.JSONException ignored){}
    }
    private void deliverPressure(String p){
        if(paused)return;
        String quoted=org.json.JSONObject.quote(p);
        js("(function(){var p="+quoted+";window.WC2_NATIVE_PRESSURE=p;if(p!=='normal'&&typeof window.WC2_ON_TRIM_MEMORY==='function')window.WC2_ON_TRIM_MEMORY(p);})();");
    }
    @Override protected void onPause(){
        paused=true;
        if(monitor!=null){monitor.setBackground(true);monitor.event("activity-pause","");}
        js("if(typeof window.WC2_NATIVE_SET_SUSPENDED==='function')window.WC2_NATIVE_SET_SUSPENDED(true);");
        if(web!=null)web.onPause();super.onPause();
    }
    @Override protected void onResume(){super.onResume();paused=false;immersive();if(web!=null)web.onResume();if(monitor!=null){monitor.setBackground(false);monitor.event("activity-resume","");}js("if(typeof window.WC2_NATIVE_SET_SUSPENDED==='function')window.WC2_NATIVE_SET_SUSPENDED(false);");publishLatest();}
    @Override public void onTrimMemory(int level){super.onTrimMemory(level);if(monitor!=null)monitor.trim(level);}
    @Override public void onLowMemory(){super.onLowMemory();if(monitor!=null)monitor.trim(80);}
    @Override public void onBackPressed(){
        if(web!=null&&pageReady){web.evaluateJavascript("(function(){if(typeof window.WC2Back==='function'){window.WC2Back();return true;}return false;})()",result->{if(!destroyed&&"false".equals(result))confirmExit();});}else confirmExit();
    }
    private void confirmExit(){new AlertDialog.Builder(this).setMessage("确定要退出游戏吗？").setNeutralButton("导出诊断",(d,w)->exportDiagnostics()).setNegativeButton("不是",null).setPositiveButton("是的",(d,w)->finish()).show();}
    private void exportDiagnostics(){
        Intent i=new Intent(Intent.ACTION_CREATE_DOCUMENT);i.addCategory(Intent.CATEGORY_OPENABLE);i.setType("text/plain");i.putExtra(Intent.EXTRA_TITLE,"WC2-memory-diagnostics.jsonl");
        try{startActivityForResult(i,EXPORT_REQUEST);}catch(Exception e){Toast.makeText(this,"无法打开文件保存器",Toast.LENGTH_SHORT).show();}
    }
    @Override protected void onActivityResult(int req,int result,Intent data){super.onActivityResult(req,result,data);if(req==EXPORT_REQUEST){if(result==RESULT_OK&&data!=null&&data.getData()!=null&&monitor!=null)monitor.exportTo(data.getData(),()->runOnUiThread(()->Toast.makeText(this,"诊断日志已导出",Toast.LENGTH_SHORT).show()));if(web==null&&!destroyed)showRendererGoneDialog();}}
    @Override protected void onDestroy(){
        destroyed=true;pageReady=false;
        if(web!=null){web.stopLoading();web.removeJavascriptInterface("bridge");web.removeJavascriptInterface("WC2Android");setContentView(new View(this));web.destroy();web=null;}
        if(server!=null){server.stop();server=null;}
        if(monitor!=null){monitor.close();monitor=null;}
        super.onDestroy();
    }
    public final class NativeBridge {
        @JavascriptInterface public String getMemorySnapshot(){MemoryMonitor m=monitor;return m==null?"{}":m.latest();}
        @JavascriptInterface public int getBridgeVersion(){return 1;}
        @JavascriptInterface public void exportDiagnostics(){runOnUiThread(()->MainActivity.this.exportDiagnostics());}
        @JavascriptInterface public void exitGame(){runOnUiThread(()->finish());}
    }
    public final class LegacyBridge {
        @JavascriptInterface public String loadBase64Image(String path){
            if(path==null)return "";if(path.startsWith(URL))path=path.substring(URL.length());
            String name=LocalWebServer.safeAsset(path);if(name==null||!name.toLowerCase(java.util.Locale.ROOT).matches(".*\\.(png|jpe?g|webp|gif)"))return "";
            try(InputStream in=getAssets().open(name,AssetManager.ACCESS_STREAMING);ByteArrayOutputStream out=new ByteArrayOutputStream()){
                byte[] buf=new byte[8192];int n;while((n=in.read(buf))!=-1){if(out.size()+n>2*1024*1024)return "";out.write(buf,0,n);}return Base64.encodeToString(out.toByteArray(),Base64.NO_WRAP);
            }catch(IOException e){return "";}
        }
    }
}
