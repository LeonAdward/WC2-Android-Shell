package com.easytech.gloryofgenerals1remake;

import android.content.res.AssetManager;
import fi.iki.elonen.NanoHTTPD;
import java.io.*;
import java.util.Locale;

/** Loopback-only server. The old localhost origin is deliberately preserved for IndexedDB. */
final class LocalWebServer extends NanoHTTPD {
    private final AssetManager assets;
    LocalWebServer(AssetManager assets) { super("127.0.0.1", 8080); this.assets=assets; }
    static String safeAsset(String path) {
        if(path==null || path.indexOf('\\')>=0 || path.indexOf('\0')>=0) return null;
        while(path.startsWith("/")) path=path.substring(1);
        if(path.isEmpty()) path="index.html";
        for(String part:path.split("/",-1)) if(part.isEmpty()||part.equals(".")||part.equals("..")) return null;
        return path;
    }
    @Override public Response serve(IHTTPSession s) {
        String host=s.getHeaders().get("host");
        if(host==null || !(host.equalsIgnoreCase("localhost:8080")||host.equals("127.0.0.1:8080"))) return newFixedLengthResponse(Response.Status.FORBIDDEN,"text/plain","Forbidden");
        if(s.getMethod()!=Method.GET && s.getMethod()!=Method.HEAD) return newFixedLengthResponse(Response.Status.METHOD_NOT_ALLOWED,"text/plain","Method not allowed");
        String name=safeAsset(s.getUri());
        if(name==null) return newFixedLengthResponse(Response.Status.FORBIDDEN,"text/plain","Forbidden");
        InputStream in=null;
        try {
            in=assets.open(name,AssetManager.ACCESS_STREAMING);
            long size=in.available();
            String range=s.getHeaders().get("range");
            long first=0,last=size-1; boolean partial=false;
            if(range!=null && range.startsWith("bytes=") && !range.contains(",") && size>0) {
                try {
                    String[] a=range.substring(6).split("-",-1);
                    if(a.length!=2) throw new IllegalArgumentException();
                    if(a[0].isEmpty()) { long count=Long.parseLong(a[1]); if(count<=0)throw new IllegalArgumentException();first=Math.max(0,size-count); }
                    else { first=Long.parseLong(a[0]); if(!a[1].isEmpty())last=Math.min(last,Long.parseLong(a[1])); }
                    if(first<0||first>=size||last<first)throw new IllegalArgumentException();
                    partial=true;
                }catch(IllegalArgumentException ex){ in.close();Response r=newFixedLengthResponse(Response.Status.RANGE_NOT_SATISFIABLE,"text/plain","");r.addHeader("Content-Range","bytes */"+size);return r; }
            }
            long skipped=0;while(skipped<first){long k=in.skip(first-skipped);if(k<=0){if(in.read()<0)throw new EOFException();k=1;}skipped+=k;}
            Response r=newFixedLengthResponse(partial?Response.Status.PARTIAL_CONTENT:Response.Status.OK,mime(name),in,partial?last-first+1:size);
            r.addHeader("Accept-Ranges","bytes");
            if(partial)r.addHeader("Content-Range","bytes "+first+"-"+last+"/"+size);
            r.addHeader("Cache-Control","no-store");
            r.addHeader("X-Content-Type-Options","nosniff");
            return r;
        }catch(IOException ex){ if(in!=null)try{in.close();}catch(IOException ignored){}return newFixedLengthResponse(Response.Status.NOT_FOUND,"text/plain","File Not Found"); }
    }
    static String mime(String name){
        String n=name.toLowerCase(Locale.ROOT);
        if(n.endsWith(".js")||n.endsWith(".mjs"))return "application/javascript";
        if(n.endsWith(".html"))return "text/html; charset=utf-8";
        if(n.endsWith(".css"))return "text/css";
        if(n.endsWith(".json"))return "application/json";
        if(n.endsWith(".xml"))return "application/xml";
        if(n.endsWith(".png"))return "image/png";
        if(n.endsWith(".jpg")||n.endsWith(".jpeg"))return "image/jpeg";
        if(n.endsWith(".webp"))return "image/webp";
        if(n.endsWith(".gif"))return "image/gif";
        if(n.endsWith(".svg"))return "image/svg+xml";
        if(n.endsWith(".ogg"))return "audio/ogg";
        if(n.endsWith(".mp3"))return "audio/mpeg";
        if(n.endsWith(".wav"))return "audio/wav";
        if(n.endsWith(".mp4"))return "video/mp4";
        if(n.endsWith(".wasm"))return "application/wasm";
        if(n.endsWith(".ktx"))return "image/ktx";
        if(n.endsWith(".ktx2"))return "image/ktx2";
        if(n.endsWith(".glb"))return "model/gltf-binary";
        if(n.endsWith(".woff2"))return "font/woff2";
        return "application/octet-stream";
    }
}
