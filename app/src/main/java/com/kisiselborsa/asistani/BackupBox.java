package com.kisiselborsa.asistani;

import java.security.SecureRandom;
import javax.crypto.*;
import javax.crypto.spec.*;
import java.nio.ByteBuffer;
import java.util.Arrays;

/** Versioned authenticated local backup. No credentials or Firebase preferences. */
public final class BackupBox {
    private static final int VERSION=0x42535431;
    public static final int LIMIT=4194304;
    public static byte[] process(byte[] input,char[] password,boolean encrypt) throws Exception {
        if(password.length<12 || input.length>LIMIT-(encrypt?48:0)) throw new IllegalArgumentException();
        byte[] salt=new byte[16], nonce=new byte[12];
        ByteBuffer header=ByteBuffer.allocate(32);
        if(encrypt){
            SecureRandom rng=new SecureRandom();
            rng.nextBytes(salt); rng.nextBytes(nonce);
            header.putInt(VERSION).put(salt).put(nonce);
        } else {
            if(input.length<48) throw new IllegalArgumentException();
            header.put(input,0,32);
            header.rewind();
            if(header.getInt()!=VERSION) throw new IllegalArgumentException();
            header.get(salt).get(nonce);
        }
        PBEKeySpec spec=new PBEKeySpec(password,salt,600000,256);
        try{
            byte[] key=SecretKeyFactory.getInstance("PBKDF2WithHmacSHA256").generateSecret(spec).getEncoded();
            Cipher cipher=Cipher.getInstance("AES/GCM/NoPadding");
            cipher.init(encrypt?Cipher.ENCRYPT_MODE:Cipher.DECRYPT_MODE,new SecretKeySpec(key,"AES"),new GCMParameterSpec(128,nonce));
            Arrays.fill(key,(byte)0);
            cipher.updateAAD(header.array());
            if(!encrypt) return cipher.doFinal(input,32,input.length-32);
            byte[] encrypted=cipher.doFinal(input);
            return ByteBuffer.allocate(32+encrypted.length).put(header.array()).put(encrypted).array();
        } finally {spec.clearPassword(); Arrays.fill(password,'\0');}
    }
}
