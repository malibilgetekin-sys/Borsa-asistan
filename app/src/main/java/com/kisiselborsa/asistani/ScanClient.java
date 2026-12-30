package com.kisiselborsa.asistani;

import java.io.*;
import java.net.*;
import javax.net.ssl.HttpsURLConnection;

public final class ScanClient {
    private ScanClient() {}
    public static URL endpoint(String origin) throws Exception {
        URI uri=new URI(origin);
        if(!"https".equals(uri.getScheme()) || uri.getHost()==null ||
                uri.getRawUserInfo()!=null || uri.getRawQuery()!=null || uri.getRawFragment()!=null ||
                !(uri.getPath().isEmpty() || uri.getPath().equals("/")))
            throw new IllegalArgumentException();
        return uri.resolve("/v1/scan/experimental").toURL();
    }

    public static String load(String origin, String token) throws Exception {
        return load(origin,token,"scan/experimental");
    }

    public static URL route(String origin,String path) throws Exception {
        if(!path.matches("catalog|status|opportunities|scan/(history|experimental)|research/[A-Z0-9.]{2,20}|market/[A-Z0-9.]{2,20}"))
            throw new IllegalArgumentException();
        return new URL(endpoint(origin),"/v1/"+path);
    }

    public static String load(String origin,String token,String path) throws Exception {
        URL endpoint=route(origin,path);
        try{return request(endpoint,token,null);}
        catch(ConnectException | SocketTimeoutException | UnknownHostException ex){
            Thread.sleep(750);
            return request(endpoint,token,null);
        }
    }
    public static String pair(String origin,String token,String action,String body) throws Exception {
        if(!action.equals("config") && !action.equals("register") && !action.equals("renew")) throw new IllegalArgumentException();
        return request(new URL(endpoint(origin),"/v1/pair/"+action),token,body);
    }
    static String cost(String origin,String token,String body)throws Exception{return request(new URL(endpoint(origin),"/v1/cost"),token,body);}
    static String privateCall(String origin,String token,String path,String body)throws Exception{if(!path.matches("sync|assistant"))throw new IOException();return request(new URL(endpoint(origin),"/v1/"+path),token,body);}
    static String vault(String origin,String token,String body)throws Exception{return request(new URL(endpoint(origin),"/v1/vault"),token,body);}
    private static String request(URL url,String token,String body) throws Exception {
        if(!token.matches("[!-~]{1,4096}")) throw new IllegalArgumentException();
        HttpsURLConnection conn=(HttpsURLConnection)url.openConnection();
        conn.setInstanceFollowRedirects(false);
        conn.setUseCaches(false);
        conn.setConnectTimeout(5000);
        conn.setReadTimeout(5000);
        conn.setRequestProperty("Authorization","Bearer "+token);
        try {
            if(body!=null){
                conn.setDoOutput(true);
                conn.setRequestMethod("POST");
                conn.setRequestProperty("Content-Type","application/json");
                try(OutputStream out=conn.getOutputStream()){out.write(body.getBytes("UTF-8"));}
            }
            int status=conn.getResponseCode();
            if(status!=200) throw new IOException("HTTP "+status);
            try(InputStream in=conn.getInputStream()){
                ByteArrayOutputStream out=new ByteArrayOutputStream();
                byte[] buf=new byte[4096];
                int n;
                while((n=in.read(buf))!=-1){
                    if(out.size()+n>524288) throw new IOException();
                    out.write(buf,0,n);
                }
                return out.toString("UTF-8");
            }
        } finally {conn.disconnect();}
    }
}
