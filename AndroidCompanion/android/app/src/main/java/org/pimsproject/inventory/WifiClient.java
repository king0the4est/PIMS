package org.pimsproject.inventory;

import android.content.Context;
import android.content.SharedPreferences;
import android.os.SystemClock;
import org.json.JSONObject;
import java.io.*;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.SecureRandom;
import java.security.cert.X509Certificate;
import java.security.cert.CertificateException;
import java.util.Locale;
import java.util.UUID;
import javax.net.ssl.*;

/** Outbound HTTPS only. The desktop certificate is pinned using the locally scanned QR. */
final class WifiClient {
    private final MainActivity activity;
    private final SharedPreferences prefs;
    private volatile boolean running=false;
    private volatile boolean foreground=false;
    private volatile long generation=0;
    private long next=0;
    private volatile String lastToken="";
    WifiClient(MainActivity a){activity=a;prefs=a.getSharedPreferences("wifi-pairing",Context.MODE_PRIVATE);}
    boolean busy(){return running;}
    boolean paired(){return prefs.contains("pin");}
    void resume(){foreground=true;next=0;}
    void pause(){foreground=false;generation++;}
    void forget(){generation++;prefs.edit().clear().apply();lastToken="";}
    void pair(String code)throws Exception {
        String[] p=code.trim().split("\\|",-1);
        if(p.length!=5||!p[0].equals("PIMS1")||!p[1].matches("[0-9]{1,3}(\\.[0-9]{1,3}){3}")||!p[2].equals("47629")||!p[3].matches("[a-f0-9]{64}")||!p[4].matches("[a-f0-9]{64}"))throw new IOException("Not a valid PIMS Wi-Fi pairing QR code.");
        String[] a=p[1].split("\\.");int[] oct=new int[4];for(int i=0;i<4;i++){oct[i]=Integer.parseInt(a[i]);if(oct[i]>255)throw new IOException("Invalid PC address");}
        if(!(oct[0]==10||oct[0]==172&&oct[1]>=16&&oct[1]<=31||oct[0]==192&&oct[1]==168||oct[0]==169&&oct[1]==254))throw new IOException("Use a private local network address.");
        String id=prefs.getString("device",UUID.randomUUID().toString().replace("-",""));
        generation++;lastToken="";next=0;prefs.edit().putString("host",p[1]).putString("port",p[2]).putString("pin",p[3]).putString("secret",p[4]).putString("device",id).apply();
    }
    void pulse(){
        if(!foreground||!paired()||running||activity.importing||activity.directToken!=null||SystemClock.elapsedRealtime()<next)return;
        next=SystemClock.elapsedRealtime()+2000;running=true;
        final long gen=generation;
        final String host=prefs.getString("host",""),port=prefs.getString("port",""),pin=prefs.getString("pin",""),secret=prefs.getString("secret",""),device=prefs.getString("device","");
        new Thread(()->{String token=null;boolean acked=false;try{
            Session s=new Session(host,port,pin,secret,device,gen);
            byte[] request=s.get("request.json",2000000);if(request==null)return;
            JSONObject r=new JSONObject(new String(request,StandardCharsets.UTF_8));String t=r.optString("token");
            if(!t.matches("[a-f0-9]{32}")||t.equals(lastToken))return;
            token=t;lastToken=t;
            if(!activity.syncRoot().isDirectory()&&!activity.syncRoot().mkdirs())throw new IOException("Cannot create sync folder");
            if(activity.syncFile("request.json").exists()||activity.directToken!=null)throw new IOException("Another synchronization is active");
            writeLocal("request.json",request);
            byte[] change=waitFile(s,t+".changes.json",120000);s.post(t+".changes.json",change);
            if(new JSONObject(new String(change,StandardCharsets.UTF_8)).has("error"))return;
            long deadline=SystemClock.elapsedRealtime()+150000;byte[] apply=null;
            while(SystemClock.elapsedRealtime()<deadline){s.check();if(s.get(t+".cancel",1024)!=null)throw new IOException("PC cancelled sync");apply=s.get(t+".apply.json",2000000);if(apply!=null)break;Thread.sleep(600);}
            if(apply==null)throw new IOException("No inventory bundle received");
            s.download(t+".bundle.zip",activity.syncFile(t+".bundle.zip"),520000000L);
            writeLocal(t+".apply.json",apply);
            byte[] ack=waitFile(s,t+".ack.json",150000);s.post(t+".ack.json",ack);acked=true;
        }catch(Exception ignored){/* idle connection errors are normal; desktop reports active sync failures. */}
        finally{
            if(token!=null){try{if(!acked)writeLocal(token+".cancel",new byte[]{1});}catch(Exception ignored){}activity.syncFile(token+".changes.json").delete();activity.syncFile(token+".ack.json").delete();}
            running=false;
        }} ,"PIMS Wi-Fi client").start();
    }
    byte[] waitFile(Session s,String name,long ms)throws Exception{
        long end=SystemClock.elapsedRealtime()+ms;File f=activity.syncFile(name);
        while(SystemClock.elapsedRealtime()<end){s.check();if(f.isFile()){try(InputStream in=new FileInputStream(f);ByteArrayOutputStream out=new ByteArrayOutputStream()){activity.copyLimited(in,out,2000000);return out.toByteArray();}}Thread.sleep(250);}throw new IOException("Phone sync timed out");
    }
    void writeLocal(String name,byte[] b)throws Exception{
        File dst=activity.syncFile(name),tmp=activity.syncFile(name+".wifi-tmp");try(FileOutputStream out=new FileOutputStream(tmp)){out.write(b);out.getFD().sync();}if(!tmp.renameTo(dst))throw new IOException("Could not stage sync file");
    }
    static String hash(byte[] value)throws Exception{StringBuilder b=new StringBuilder();for(byte x:MessageDigest.getInstance("SHA-256").digest(value))b.append(String.format(Locale.ROOT,"%02x",x&255));return b.toString();}
    final class Session {
        final String base,secret,device,pin;final long gen;final SSLSocketFactory factory;
        Session(String host,String port,String pin,String secret,String device,long gen)throws Exception{
            base="https://"+host+":"+port+"/";this.secret=secret;this.device=device;this.pin=pin;this.gen=gen;
            TrustManager[] trust={new X509TrustManager(){
                public X509Certificate[] getAcceptedIssuers(){return new X509Certificate[0];}
                public void checkClientTrusted(X509Certificate[] c,String a)throws CertificateException{throw new CertificateException("Not a server");}
                public void checkServerTrusted(X509Certificate[] c,String a)throws CertificateException{try{if(c==null||c.length==0||!MessageDigest.isEqual(hash(c[0].getEncoded()).getBytes(StandardCharsets.US_ASCII),pin.getBytes(StandardCharsets.US_ASCII)))throw new CertificateException("PIMS certificate pin does not match");c[0].checkValidity();}catch(Exception e){throw new CertificateException(e);}}
            }};
            SSLContext context=SSLContext.getInstance("TLS");context.init(null,trust,new SecureRandom());factory=context.getSocketFactory();
        }
        void check()throws IOException{if(!foreground||gen!=generation)throw new IOException("Wi-Fi session stopped");}
        HttpsURLConnection connect(String name)throws Exception{
            check();HttpsURLConnection c=(HttpsURLConnection)new URL(base+name).openConnection(java.net.Proxy.NO_PROXY);
            c.setSSLSocketFactory(factory); // Exact pinned leaf certificate supplies server identity, not DNS.
            c.setHostnameVerifier((hostname,session)->{try{return MessageDigest.isEqual(hash(session.getPeerCertificates()[0].getEncoded()).getBytes(StandardCharsets.US_ASCII),pin.getBytes(StandardCharsets.US_ASCII));}catch(Exception e){return false;}});
            c.setInstanceFollowRedirects(false);c.setConnectTimeout(2000);c.setReadTimeout(10000);c.setUseCaches(false);c.setRequestProperty("Authorization","Bearer "+secret);c.setRequestProperty("X-PIMS-Device",device);return c;
        }
        byte[] get(String name,long max)throws Exception{
            HttpsURLConnection c=connect(name);try{int code=c.getResponseCode();if(code==404)return null;if(code!=200)throw new IOException("PC rejected Wi-Fi connection: "+code);try(InputStream in=c.getInputStream();ByteArrayOutputStream out=new ByteArrayOutputStream()){activity.copyLimited(in,out,max);return out.toByteArray();}}finally{c.disconnect();}
        }
        void post(String name,byte[] value)throws Exception{
            HttpsURLConnection c=connect(name);try{c.setRequestMethod("POST");c.setDoOutput(true);c.setFixedLengthStreamingMode(value.length);try(OutputStream out=c.getOutputStream()){out.write(value);}if(c.getResponseCode()!=200)throw new IOException("PC did not accept response");}finally{c.disconnect();}
        }
        void download(String name,File dst,long max)throws Exception{
            HttpsURLConnection c=connect(name);File tmp=new File(dst.getParentFile(),dst.getName()+".wifi-tmp");try{if(c.getResponseCode()!=200)throw new IOException("Inventory bundle unavailable");try(InputStream in=c.getInputStream();FileOutputStream out=new FileOutputStream(tmp)){byte[] b=new byte[65536];int n;long total=0;while((n=in.read(b))!=-1){check();total+=n;if(total>max)throw new IOException("Bundle too large");out.write(b,0,n);}out.getFD().sync();}if(!tmp.renameTo(dst))throw new IOException("Could not stage inventory bundle");}finally{c.disconnect();tmp.delete();}
        }
    }
}
