package org.pimsproject.inventory;

import java.io.*;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.*;
import java.util.zip.*;

/** Export-only recovery archive; no pairing secrets or transport credentials. */
final class PhoneRecovery {
    static final long MAX_ARCHIVE=530000000L;
    private static void entry(ZipOutputStream z,String name,byte[] data)throws IOException{
        z.putNextEntry(new ZipEntry(name));z.write(data);z.closeEntry();
    }
    static void write(File target,String state,String changes,File photos)throws IOException{
        byte[] stateBytes=state.getBytes(StandardCharsets.UTF_8), edits=changes.getBytes(StandardCharsets.UTF_8);
        if(stateBytes.length>1700000||edits.length>2000000)throw new IOException("Recovery records exceed limit");
        try(FileOutputStream f=new FileOutputStream(target);ZipOutputStream z=new ZipOutputStream(f)){
            entry(z,"README.txt",("PIMS phone recovery archive. Keep private; not encrypted. This archive is for manual review, not automatic inventory import. phone-state.json contains the prior phone records, categories and settings. pending-changes.json contains edits with the OLD inventory identity. Do not change its identity or automatically import it into the restored PC; review and re-enter needed edits manually. photos/ and branding/ contain the old images. No pairing secrets.\n").getBytes(StandardCharsets.UTF_8));
            entry(z,"phone-state.json",stateBytes);entry(z,"pending-changes.json",edits);
            long total=0;if(photos!=null){File[] files=photos.listFiles();if(files==null)throw new IOException("Cannot read existing phone photos");if(files.length>10004)throw new IOException("Too many recovery images");
                for(File file:files){String name=file.getName();String path;
                    if(name.matches("brand-(logo|portrait|icon)\\.png"))path="branding/"+name.substring(6);
                    else if(name.matches("[A-Za-z0-9_-]{1,100}\\.(png|gif)"))path="photos/"+name;
                    else throw new IOException("Unexpected file in phone image folder");
                    if(!file.isFile())throw new IOException("Invalid recovery image");
                    z.putNextEntry(new ZipEntry(path));try(InputStream in=new FileInputStream(file)){byte[] b=new byte[16384];int n;long size=0;while((n=in.read(b))!=-1){size+=n;total+=n;if(size>15000000||total>500000000)throw new IOException("Recovery images exceed limit");z.write(b,0,n);}}z.closeEntry();
                }
            }z.finish();z.flush();f.getFD().sync();
        }
        if(target.length()>MAX_ARCHIVE)throw new IOException("Recovery ZIP exceeds limit");
    }
    private static byte[] digest(InputStream in)throws Exception{MessageDigest md=MessageDigest.getInstance("SHA-256");byte[] b=new byte[65536];int n;long total=0;while((n=in.read(b))!=-1){total+=n;if(total>MAX_ARCHIVE)throw new IOException("Recovery ZIP exceeds limit");md.update(b,0,n);}return md.digest();}
    static void verifyCopy(File expected,InputStream actual)throws Exception{try(InputStream in=new FileInputStream(expected)){if(!MessageDigest.isEqual(digest(in),digest(actual)))throw new IOException("Recovery ZIP verification failed; phone inventory was not replaced");}}
}
