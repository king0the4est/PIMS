import java.io.*;
import java.nio.*;
import java.nio.charset.StandardCharsets;
import java.util.*;
import java.util.zip.*;

/** Java 17 source-mode tool: verifies actual class definitions, not references. */
public class VerifyScannerDex {
    static final Set<String> REQUIRED = Set.of(
        "Landroidx/core/content/ContextCompat;",
        "Landroidx/core/app/ActivityCompat;",
        "Landroidx/fragment/app/Fragment;",
        "Lcom/journeyapps/barcodescanner/CaptureActivity;",
        "Lcom/journeyapps/barcodescanner/CaptureManager;",
        "Lcom/google/zxing/qrcode/QRCodeReader;",
        "Lorg/pimsproject/inventory/PimsPairScannerActivity;");
    static void check(boolean ok, String msg) throws IOException { if (!ok) throw new IOException(msg); }
    static int u32(ByteBuffer b, int off) { return b.getInt(off); }
    static void table(byte[] dex,int off,int count,int width) throws IOException {
        check(off>=0 && count>=0 && (long)off+(long)count*width<=dex.length,"Invalid DEX table");
    }
    static void inspect(byte[] dex,Set<String> found) throws IOException {
        check(dex.length>=112 && dex[0]=='d' && dex[1]=='e' && dex[2]=='x' && dex[3]=='\n',"Invalid DEX header");
        ByteBuffer b=ByteBuffer.wrap(dex).order(ByteOrder.LITTLE_ENDIAN);
        check(u32(b,40)==0x12345678,"Unsupported DEX byte order");
        int ns=u32(b,56), so=u32(b,60), nt=u32(b,64), to=u32(b,68), nc=u32(b,96), co=u32(b,100);
        table(dex,so,ns,4); table(dex,to,nt,4); table(dex,co,nc,32);
        for(int i=0;i<nc;i++) {
            int ti=u32(b,co+i*32); check(ti>=0&&ti<nt,"Invalid class index");
            int si=u32(b,to+ti*4); check(si>=0&&si<ns,"Invalid descriptor index");
            int pos=u32(b,so+si*4); check(pos>=0&&pos<dex.length,"Invalid descriptor offset");
            // Skip the ULEB128 UTF-16 length. Required descriptors are ASCII.
            int bytes=0;
            while(true) { check(pos<dex.length&&++bytes<=5,"Invalid descriptor length"); if((dex[pos++]&128)==0) break; }
            int end=pos; while(end<dex.length&&dex[end]!=0) end++;
            check(end<dex.length,"Unterminated descriptor");
            String name=new String(dex,pos,end-pos,StandardCharsets.UTF_8);
            if(REQUIRED.contains(name)) found.add(name);
        }
    }
    public static void main(String[] args) {
        try {
            check(args.length==1,"Usage: java VerifyScannerDex.java <apk>");
            Set<String> found=new HashSet<>(); int count=0;
            try(ZipFile zip=new ZipFile(args[0])) {
                for(Enumeration<? extends ZipEntry> e=zip.entries();e.hasMoreElements();) {
                    ZipEntry entry=e.nextElement();
                    if(!entry.getName().matches("classes(?:[0-9]+)?\\.dex")) continue;
                    try(InputStream in=zip.getInputStream(entry)) { inspect(in.readAllBytes(),found); }
                    count++;
                }
            }
            check(count>0,"APK has no DEX files");
            Set<String> missing=new TreeSet<>(REQUIRED); missing.removeAll(found);
            check(missing.isEmpty(),"Missing scanner class definitions: "+missing);
            System.out.println("APK SCANNER DEPENDENCIES VERIFIED: "+found.size()+" required classes in "+count+" DEX file(s).");
        } catch(Exception e) { System.err.println("APK scanner verification failed: "+e.getMessage()); System.exit(1); }
    }
}
