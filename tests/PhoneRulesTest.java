import com.kisiselborsa.asistani.PhoneRules;
import java.util.*;
public class PhoneRulesTest{
 public static void main(String[] args){
  for(String s:new String[]{"0.09","0,09","0.0900"}) assert PhoneRules.fee(s)==.0009;
  for(String s:new String[]{"","0,0.9","0..09","-1","NaN","11"})try{PhoneRules.fee(s);throw new AssertionError();}catch(IllegalArgumentException ok){}
  assert !PhoneRules.same("ABCDE","ABXDE.IS")&&!PhoneRules.same("DEFG","DEFGH.IS")&&PhoneRules.same("ABC","ABC.IS");
  List<Double> a=new ArrayList<>();
  assert PhoneRules.study(a).contains("81");
  for(int i=0;i<100;i++)a.add(100.+i);
  assert PhoneRules.study(a).contains("30 doğru")&&PhoneRules.study(a).contains("üstünlük yok");
  System.out.println("PASS fees both separators, ticker isolation, walk-forward model");
 }
}
