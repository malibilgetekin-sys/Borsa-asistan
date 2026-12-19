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
        if(!path.matches("scan/(history|experimental)|research/[A-Z0-9.]{2,20}|market/[A-Z0-9.]{2,20}"))
            throw new IllegalArgumentException();
        return new URL(endpoint(origin),"/v1/"+path);
    }

    public static String load(String origin,String token,String path) throws Exception {
        if(!token.matches("[!-~]{1,4096}")) throw new IllegalArgumentException();
        HttpsURLConnection conn=(HttpsURLConnection)route(origin,path).openConnection();
        conn.setInstanceFollowRedirects(false);
        conn.setUseCaches(false);
        conn.setConnectTimeout(5000);
        conn.setReadTimeout(5000);
        conn.setRequestProperty("Authorization","Bearer "+token);
        try {
            if(conn.getResponseCode()!=200) throw new IOException();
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
