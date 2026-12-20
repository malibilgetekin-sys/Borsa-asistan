package com.kisiselborsa.asistani;
import java.math.BigDecimal;
import java.util.*;
public final class PhoneRules {
    public static double fee(String text){
        String s=text.trim().replace(',','.');
        if(!s.matches("[0-9]{1,2}([.][0-9]{1,6})?"))throw new IllegalArgumentException();
        BigDecimal p=new BigDecimal(s);
        if(p.compareTo(BigDecimal.TEN)>0)throw new IllegalArgumentException();
        return p.movePointLeft(2).doubleValue();
    }
    public static boolean same(String code,String ticker){
        return code.matches("[A-Z0-9]{2,12}") && (code+".IS").equals(ticker);
    }
    // Small online logistic classifier. Predict each held-out day before updating.
    public static String study(List<Double> close){
        int n=close.size();
        if(n<81)return "Yerel model için en az 81 kapanış gerekli.";
        double[] w=new double[3];
        int hit=0,total=0,up=0;
        for(int i=5;i<n;i++){
            double c=close.get(i);
            if(!(c>0)||!Numbers.finite(c))return "Model için veri geçersiz.";
            double[] x={1,Math.tanh(30*(c/close.get(i-1)-1)),Math.tanh(10*(c/close.get(i-5)-1))};
            double z=0;
            for(int j=0;j<3;j++)z+=w[j]*x[j];
            double p=1/(1+Math.exp(-z));
            if(i==n-1){
                String direction=hit<=Math.max(up,total-up)||Math.abs(p-.5)<.05?"Belirgin üstünlük yok":p>.5?"Yükseliş eğilimi":"Yükseliş eğilimi zayıf";
                return "Yerel makine öğrenmesi · "+direction+"\nLojistik model, son "+total+" günlük ileri testte "+hit+" doğru. Sabit sınıf karşılaştırması "+Math.max(up,total-up)+". Gecikmeli kapanış çalışması, işlem sinyali üretmez.";
            }
            int y=close.get(i+1)>c?1:0;
            if(i>=n-31){total++;up+=y;if((p>=.5)==(y==1))hit++;}
            for(int j=0;j<3;j++)w[j]+=.08*(y-p)*x[j];
        }
        throw new IllegalStateException();
    }
}
