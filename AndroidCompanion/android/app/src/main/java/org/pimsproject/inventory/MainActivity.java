package org.pimsproject.inventory;

import android.app.*;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import java.security.MessageDigest;
import android.content.*;
import android.database.Cursor;
import android.database.sqlite.SQLiteDatabase;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.drawable.GradientDrawable;
import java.util.zip.*;
import android.net.Uri;
import android.text.*;
import android.view.*;
import android.widget.*;
import org.json.*;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.*;

/** Native Android companion, local SQLite; USB and pinned local HTTPS exchange. */
public class MainActivity extends Activity {
    static final int OPEN=101, SAVE=102, PAIR_QR=103, RECOVERY_SAVE=104;
    static final int BG=Color.rgb(7,17,23), PANEL=Color.rgb(16,34,42), GREEN=Color.rgb(45,235,164), FG=Color.rgb(230,240,234);
    static final String[] TEXT={"name","model","unit","kind","supplier","url","orderedDate","eta","location","stage","notes"};
    static final String[] NUM={"purchased","received","used","paid"};
    SQLiteDatabase db; JSONObject state; LinearLayout list; EditText search; Spinner filter,project; TextView summary; String exportText; volatile boolean importing=false; WifiClient wifi; TextView wifiStatus;
    JSONObject obj(String s) throws Exception {return new JSONObject(s);}
    JSONObject records(){return state.optJSONObject("records");}
    JSONObject pending(){return state.optJSONObject("pending");}
    int dp(int n){return (int)(n*getResources().getDisplayMetrics().density+.5f);}
    LinearLayout col(){LinearLayout l=new LinearLayout(this);l.setOrientation(LinearLayout.VERTICAL);return l;}
    TextView label(String s,int size,int color){TextView t=new TextView(this);t.setText(s);t.setTextSize(size);t.setTextColor(color);return t;}
    Button btn(String s,View.OnClickListener fn){Button b=new Button(this);b.setText(s);b.setAllCaps(false);b.setOnClickListener(fn);return b;}
    void error(Exception e){new AlertDialog.Builder(this).setTitle("Inventory").setMessage(e.getMessage()==null?e.toString():e.getMessage()).setPositiveButton("OK",null).show();}
    void persist(JSONObject next) throws Exception {ContentValues cv=new ContentValues();cv.put("id",1);String payload=next.toString();if(payload.getBytes(StandardCharsets.UTF_8).length>1700000)throw new IOException("Inventory too large for this build");cv.put("payload",payload);if(db.insertWithOnConflict("state",null,cv,SQLiteDatabase.CONFLICT_REPLACE)<0)throw new IOException("Could not save inventory");state=next;}
    @Override public void onCreate(Bundle b){super.onCreate(b);try{
        db=openOrCreateDatabase("inventory.sqlite3",MODE_PRIVATE,null);db.execSQL("CREATE TABLE IF NOT EXISTS state (id INTEGER PRIMARY KEY, payload TEXT NOT NULL)");
        try(Cursor c=db.rawQuery("SELECT payload FROM state WHERE id=1",null)){state=c.moveToFirst()?obj(c.getString(0)):obj("{\"inventory_id\":\"\",\"records\":{},\"pending\":{}}");}
        cleanupPhotos();wifi=new WifiClient(this);screen();
    }catch(Exception e){error(e);}}
    ImageView brandLogo, brandPortrait; TextView brandTitle;
    JSONObject branding(){JSONObject b=state.optJSONObject("customization");return b==null?new JSONObject():b;}
    void updateBrand(){if(brandTitle==null)return;brandTitle.setText(branding().optString("name","My Project")+" / "+branding().optString("tagline","Inventory Management System"));for(int i=0;i<2;i++){ImageView view=i==0?brandLogo:brandPortrait;String role=i==0?"logo":"portrait";String dir=state.optString("photoDir","");File f=new File(new File(photoRoot(),dir),"brand-"+role+".png");Bitmap image=dir.isEmpty()?null:BitmapFactory.decodeFile(f.getAbsolutePath());if(image!=null)view.setImageBitmap(image);else view.setImageResource(i==0?R.drawable.pims_logo:R.drawable.pims_portrait);}}
    void screen(){LinearLayout main=col();main.setBackgroundColor(BG);main.setPadding(dp(12),dp(10),dp(12),dp(10));setContentView(main);LinearLayout header=new LinearLayout(this);header.setGravity(Gravity.CENTER_VERTICAL);ImageView logo=brandLogo=new ImageView(this);logo.setImageResource(R.drawable.pims_logo);logo.setScaleType(ImageView.ScaleType.FIT_CENTER);header.addView(logo,new LinearLayout.LayoutParams(0,dp(56),1));ImageView face=brandPortrait=new ImageView(this);face.setImageResource(R.drawable.pims_portrait);face.setScaleType(ImageView.ScaleType.FIT_CENTER);header.addView(face,new LinearLayout.LayoutParams(dp(58),dp(58)));main.addView(header);brandTitle=label("PIMS",13,FG);main.addView(brandTitle);updateBrand();summary=label("",14,FG);main.addView(summary);main.addView(label("Keep this screen open while syncing from PC",11,GREEN)); wifiStatus=label(wifi.paired()?"Wi-Fi paired":"Wi-Fi not paired",11,GREEN);main.addView(wifiStatus);main.addView(btn("Pair Wi-Fi / forget pairing",v->wifiMenu()));
        LinearLayout actions=new LinearLayout(this);actions.addView(btn("Import inventory + photos",v->open()),new LinearLayout.LayoutParams(0,-2,1));actions.addView(btn("Export changes",v->export()),new LinearLayout.LayoutParams(0,-2,1));main.addView(actions);main.addView(btn("+ Add component",v->{if(state.optString("inventory_id").isEmpty()){new AlertDialog.Builder(this).setMessage("Import the PC inventory first.").setPositiveButton("OK",null).show();return;}try{edit(blank(),0);}catch(Exception e){error(e);}}));
        search=new EditText(this);search.setSingleLine(true);search.setHint("Search components");main.addView(search);filter=new Spinner(this);filter.setAdapter(adapter(Arrays.asList("All components","Shared components","Shopping list","Awaiting delivery","Purchased","Received","Needs verification","Archived")));main.addView(filter);project=new Spinner(this);main.addView(project);ScrollView sc=new ScrollView(this);list=col();sc.addView(list);main.addView(sc,new LinearLayout.LayoutParams(-1,0,1));
        search.addTextChangedListener(new TextWatcher(){public void beforeTextChanged(CharSequence s,int st,int c,int a){}public void onTextChanged(CharSequence s,int st,int before,int c){render();}public void afterTextChanged(Editable e){}});AdapterView.OnItemSelectedListener listener=new AdapterView.OnItemSelectedListener(){public void onItemSelected(AdapterView<?> p,View v,int pos,long id){render();}public void onNothingSelected(AdapterView<?> p){}};filter.setOnItemSelectedListener(listener);project.setOnItemSelectedListener(listener);projects();render();}
    ArrayAdapter<String> adapter(List<String> a){ArrayAdapter<String> x=new ArrayAdapter<>(this,android.R.layout.simple_spinner_item,a);x.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item);return x;}
    void wifiMenu(){new AlertDialog.Builder(this).setTitle("Wi-Fi pairing").setMessage("On your PC, click PAIR PHONE / WI-FI. Scan the QR displayed by your own PC. Never scan a pairing code from an untrusted source.").setPositiveButton("Scan QR inside PIMS",(d,i)->openPairScanner()).setNeutralButton("Forget",(d,i)->{wifi.forget();wifiStatus.setText("Wi-Fi not paired");}).setNegativeButton("Cancel",null).show();}
    void openPairScanner(){
        try{
            // An explicit component in our own package: never resolve an external QR app.
            Intent scan=new Intent(this,PimsPairScannerActivity.class);
            scan.setAction("com.google.zxing.client.android.SCAN");
            scan.putExtra("SCAN_FORMATS","QR_CODE");
            scan.putExtra("SCAN_MODE","QR_CODE_MODE");
            scan.putExtra("PROMPT_MESSAGE","PIMS — scan the private pairing QR on your PC");
            scan.putExtra("BEEP_ENABLED",false);
            scan.putExtra("BARCODE_IMAGE_ENABLED",false);
            startActivityForResult(scan,PAIR_QR);
        }catch(Exception e){error(e);}
    }
    void projects(){String selected=String.valueOf(project.getSelectedItem());LinkedHashSet<String> p=new LinkedHashSet<>();JSONArray configured=branding().optJSONArray("categories");if(configured!=null)for(int j=0;j<configured.length();j++)p.add(configured.optString(j));for(Iterator<String> it=records().keys();it.hasNext();){JSONObject r=records().optJSONObject(it.next()).optJSONObject("data");r.optJSONObject("allocations").keys().forEachRemaining(p::add);}ArrayList<String> a=new ArrayList<>();a.add("All divisions");a.addAll(p);project.setAdapter(adapter(a));int pos=a.indexOf(selected);if(pos>=0)project.setSelection(pos);}
    Double n(JSONObject r,String k){Object v=r.opt(k);return v instanceof Number?((Number)v).doubleValue():null;}
    String fmt(Double n){return n==null?"—":(n==Math.rint(n)?String.format(Locale.US,"%.0f",n):String.format(Locale.US,"%.4f",n).replaceAll("0+$",""));}
    Double[] calc(JSONObject r){JSONObject a=r.optJSONObject("allocations");Double req=0d;for(Iterator<String> i=a.keys();i.hasNext();){Double q=n(a,i.next());if(q==null){req=null;break;}req=r.optString("kind").equals("reusable")?Math.max(req,q):req+q;}Double rec=n(r,"received"),p=n(r,"purchased");Double in=rec!=null&&p!=null?Math.max(0,p-rec):null;Double need=null;if(req!=null&&rec!=null){if(rec>=req)need=0d;else if(in!=null)need=Math.max(0,req-rec-in);}return new Double[]{req,in,need};}
    void render(){if(list==null)return;list.removeAllViews();String f=filter.getSelectedItem()==null?"All components":String.valueOf(filter.getSelectedItem()),pr=project.getSelectedItem()==null?"All divisions":String.valueOf(project.getSelectedItem()),q=search.getText().toString().toLowerCase(Locale.ROOT);ArrayList<JSONObject> rows=new ArrayList<>();int active=0,shared=0;double paid=0;for(Iterator<String> it=records().keys();it.hasNext();){JSONObject r=records().optJSONObject(it.next()).optJSONObject("data");rows.add(r);if(!r.optBoolean("archived")){active++;if(r.optJSONObject("allocations").length()>1)shared++;}if(n(r,"paid")!=null)paid+=n(r,"paid");}summary.setText(state.optString("inventory_id").isEmpty()?"Import inventory + photos to begin.":String.format(Locale.US,"%d components  •  %d shared  •  $%,.2f recorded\n%d pending edits",active,shared,paid,pending().length()));rows.sort(Comparator.comparing(r->r.optString("name").toLowerCase(Locale.ROOT)));
        for(JSONObject r:rows){JSONObject a=r.optJSONObject("allocations");Double[] c=calc(r);boolean sh=a.length()>1;if(r.optBoolean("archived")!=f.equals("Archived")||(!pr.equals("All divisions")&&!a.has(pr))||(!q.isEmpty()&&!r.toString().toLowerCase(Locale.ROOT).contains(q)))continue;boolean show=true;switch(f){case "Shared components":show=sh;break;case "Shopping list":show=c[2]!=null&&c[2]>0;break;case "Awaiting delivery":show=c[1]!=null&&c[1]>0;break;case "Purchased":show=r.optDouble("purchased",0)>0;break;case "Received":show=r.optDouble("received",0)>0;break;case "Needs verification":show=c[0]==null||n(r,"received")==null||n(r,"purchased")==null||r.optString("stage").equals("Unverified");break;}if(!show)continue;
            LinearLayout card=col();GradientDrawable border=new GradientDrawable();border.setColor(PANEL);border.setCornerRadius(dp(8));border.setStroke(dp(1),Color.rgb(37,104,97));card.setBackground(border);card.setPadding(dp(12),dp(9),dp(12),dp(9));LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,-2);lp.bottomMargin=dp(6);list.addView(card,lp);LinearLayout head=new LinearLayout(this);head.setGravity(Gravity.CENTER_VERTICAL);Bitmap photo=thumbnail(r.optString("id"));if(photo!=null){ImageView iv=new ImageView(this);iv.setImageBitmap(photo);iv.setScaleType(ImageView.ScaleType.FIT_CENTER);LinearLayout.LayoutParams ip=new LinearLayout.LayoutParams(dp(64),dp(64));ip.rightMargin=dp(10);head.addView(iv,ip);}TextView name=label(r.optString("name")+(sh?"   ◆ Shared ("+a.length()+")":""),17,sh?GREEN:FG);name.setTypeface(null,Typeface.BOLD);head.addView(name,new LinearLayout.LayoutParams(0,-2,1));card.addView(head);StringBuilder p=new StringBuilder();a.keys().forEachRemaining(k->p.append(k).append(": ").append(fmt(n(a,k))).append("\n"));card.addView(label(p.toString()+"Required "+fmt(c[0])+"  |  Received "+fmt(n(r,"received"))+"  |  Buy "+fmt(c[2]),13,FG));String status;int color;if(r.optBoolean("archived")){status="ARCHIVED";color=FG;}else if(c[2]!=null&&c[2]>0){status="NEED TO PURCHASE";color=0xffff8b8b;}else if(c[1]!=null&&c[1]>0){status="AWAITING DELIVERY";color=0xffffc15b;}else if(n(r,"received")!=null&&n(r,"received")>0){status="RECEIVED / OWNED";color=GREEN;}else if(n(r,"purchased")!=null&&n(r,"purchased")>0){status="PURCHASED / VERIFY";color=0xff7dd9ff;}else{status="NEEDS VERIFICATION";color=0xffffc15b;}card.addView(label(status,13,color));LinearLayout buttons=new LinearLayout(this);int rev=records().optJSONObject(r.optString("id")).optInt("rev");buttons.addView(btn("View details",v->edit(r,rev)),new LinearLayout.LayoutParams(0,-2,1));if(c[1]!=null&&c[1]>0&&!r.optBoolean("archived"))buttons.addView(btn("Mark received",v->receive(r,rev,c[1])),new LinearLayout.LayoutParams(0,-2,1));card.addView(buttons);}}
    JSONObject blank()throws Exception{JSONObject r=new JSONObject();r.put("id",UUID.randomUUID().toString());for(String k:TEXT)r.put(k,"");for(String k:NUM)r.put(k,JSONObject.NULL);r.put("unit","pcs");r.put("kind","consumable");r.put("stage","Unverified");r.put("archived",false);r.put("allocations",new JSONObject().put(branding().optJSONArray("categories")!=null?branding().optJSONArray("categories").optString(0,"General"):"General",JSONObject.NULL));return r;}
    void edit(JSONObject r,int rev){ScrollView scroll=new ScrollView(this);LinearLayout form=col();form.setPadding(dp(16),dp(8),dp(16),dp(8));scroll.addView(form);Map<String,EditText> fields=new LinkedHashMap<>();String[] keys={"name","model","unit","kind","purchased","received","used","paid","supplier","url","orderedDate","eta","location","stage","notes"};for(String k:keys){form.addView(label(k,13,GREEN));EditText e=new EditText(this);e.setText(r.isNull(k)?"":r.optString(k));e.setSingleLine(!k.equals("notes"));if(Arrays.asList(NUM).contains(k))e.setInputType(8194);form.addView(e);fields.put(k,e);}form.addView(label("Project allocations: one division = quantity per line. Blank quantity = unknown.",13,GREEN));EditText ae=new EditText(this);StringBuilder a=new StringBuilder();JSONObject old=r.optJSONObject("allocations");old.keys().forEachRemaining(k->a.append(k).append(" = ").append(old.isNull(k)?"":old.optString(k)).append("\n"));ae.setText(a);form.addView(ae);CheckBox archived=new CheckBox(this);archived.setText("Archived");archived.setChecked(r.optBoolean("archived"));form.addView(archived);AlertDialog d=new AlertDialog.Builder(this).setTitle("Component").setView(scroll).setNegativeButton("Cancel",null).setPositiveButton("Save",null).create();d.setOnShowListener(x->d.getButton(-1).setOnClickListener(v->{try{JSONObject next=obj(r.toString());for(String k:keys){String val=fields.get(k).getText().toString().trim();next.put(k,Arrays.asList(NUM).contains(k)?parse(val):val);}JSONObject alloc=new JSONObject();for(String line:ae.getText().toString().split("\n")){if(line.trim().isEmpty())continue;int at=line.lastIndexOf('=');if(at<1)throw new Exception("Use division = quantity");String p=line.substring(0,at).trim();if(p.isEmpty()||alloc.has(p)||p.length()>60||p.equalsIgnoreCase("All divisions")||p.contains("="))throw new Exception("Invalid or duplicate division");alloc.put(p,parse(line.substring(at+1).trim()));}next.put("allocations",alloc);next.put("archived",archived.isChecked());validate(next);ArrayList<String> dup=new ArrayList<>();for(Iterator<String> it=records().keys();it.hasNext();){JSONObject other=records().getJSONObject(it.next()).getJSONObject("data");if(!other.optString("id").equals(next.optString("id"))&&!other.optBoolean("archived")&&(same(other,next,"name")||same(other,next,"model")))dup.add(other.optString("name"));}if(!dup.isEmpty())new AlertDialog.Builder(this).setTitle("Possible duplicate").setMessage(String.join(", ",dup)).setNegativeButton("Cancel",null).setPositiveButton("Save separately",(di,i)->saveEdit(next,rev,d)).show();else saveEdit(next,rev,d);}catch(Exception e){error(e);}}));d.show();}
    boolean same(JSONObject a,JSONObject b,String k){String x=a.optString(k).toLowerCase(Locale.ROOT).replaceAll("[^a-z0-9]","");return !x.isEmpty()&&x.equals(b.optString(k).toLowerCase(Locale.ROOT).replaceAll("[^a-z0-9]",""));}
    Object parse(String s)throws Exception{if(s.isEmpty())return JSONObject.NULL;double x=Double.parseDouble(s);if(!Double.isFinite(x)||x<0||x>1e9)throw new Exception("Invalid quantity or price");return x;}
    void validate(JSONObject r)throws Exception{if(r.optString("name").trim().isEmpty()||r.optString("unit").trim().isEmpty()||r.getJSONObject("allocations").length()==0)throw new Exception("Name, unit and projects required");if(!Arrays.asList("consumable","reusable").contains(r.optString("kind")))throw new Exception("Type must be consumable or reusable");Double u=n(r,"used"),rec=n(r,"received");if(u!=null&&rec!=null&&u>rec)throw new Exception("Used exceeds received");}
    void saveEdit(JSONObject r,int rev,AlertDialog dialog){try{if(importing)throw new IOException("Finish the inventory import before editing.");JSONObject next=obj(state.toString());String id=r.getString("id");JSONObject current=records().optJSONObject(id);if((current==null?0:current.getInt("rev"))!=rev)throw new Exception("This component changed. Close and reopen its editor.");JSONObject pend=next.getJSONObject("pending");int base=pend.has(id)?pend.getJSONObject(id).getInt("base"):rev;pend.put(id,new JSONObject().put("base",base).put("data",r));next.getJSONObject("records").put(id,new JSONObject().put("rev",base).put("data",r));persist(next);if(dialog!=null)dialog.dismiss();projects();render();}catch(Exception e){error(e);}}
    void open(){if(importing||directToken!=null||wifi.busy()){error(new IOException("Finish synchronization before importing."));return;}Intent i=new Intent(Intent.ACTION_OPEN_DOCUMENT);i.setType("*/*");i.addCategory(Intent.CATEGORY_OPENABLE);startActivityForResult(i,OPEN);}
    void export(){try{if(state.optString("inventory_id").isEmpty())throw new Exception("Import PC inventory first");exportText=new JSONObject().put("schema",2).put("type","pims-changes").put("inventory_id",state.getString("inventory_id")).put("changes",pending()).toString(2);Intent i=new Intent(Intent.ACTION_CREATE_DOCUMENT);i.setType("application/json");i.putExtra(Intent.EXTRA_TITLE,"PIMS-phone-changes.json");i.addCategory(Intent.CATEGORY_OPENABLE);startActivityForResult(i,SAVE);}catch(Exception e){error(e);}}
    @Override protected void onActivityResult(int request,int result,Intent data){super.onActivityResult(request,result,data);if(request==PAIR_QR){if(result==RESULT_OK&&data!=null){try{String code=data.getStringExtra("SCAN_RESULT");if(code==null)throw new IOException("PIMS scanner did not return a pairing code.");wifi.pair(code);wifiStatus.setText("Wi-Fi paired — keep PIMS open");}catch(Exception e){error(e);}}return;}if(request==RECOVERY_SAVE){finishRecoveryPicker(result,data);return;}if(result!=RESULT_OK||data==null||data.getData()==null)return;try{Uri uri=data.getData();if(request==SAVE){try(OutputStream out=getContentResolver().openOutputStream(uri,"wt")){if(out==null)throw new Exception("Export unavailable; retry");String payload=new JSONObject().put("schema",2).put("type","pims-changes").put("inventory_id",state.getString("inventory_id")).put("changes",pending()).toString(2);out.write(payload.getBytes(StandardCharsets.UTF_8));}Toast.makeText(this,"Changes exported; pending edits retained until PC snapshot returns",Toast.LENGTH_LONG).show();}else if(request==OPEN){if(importing||directToken!=null||wifi.busy())throw new IOException("Finish synchronization before importing.");loadBundle(uri);}}catch(Exception e){error(e);}}
    void importSnapshot(JSONObject incoming,String photoDir)throws Exception{if(incoming.optInt("schema")!=2||!incoming.optString("type").equals("pims-snapshot")||incoming.optString("inventory_id").isEmpty())throw new Exception("Not a PC snapshot");String current=state.optString("inventory_id");boolean switching=!current.isEmpty()&&!current.equals(incoming.getString("inventory_id"));JSONObject rs=incoming.getJSONObject("records");for(Iterator<String> i=rs.keys();i.hasNext();){String id=i.next();JSONObject v=rs.getJSONObject(id);if(v.getInt("rev")<1||!id.equals(v.getJSONObject("data").getString("id")))throw new Exception("Invalid record");validate(v.getJSONObject("data"));}JSONObject next=new JSONObject().put("inventory_id",incoming.getString("inventory_id")).put("records",rs).put("pending",new JSONObject()).put("customization",incoming.optJSONObject("customization"));next.put("photoDir",photoDir==null?state.optString("photoDir",""):photoDir);if(switching){if(photoDir==null||!incoming.getString("inventory_id").matches("[a-f0-9]{32}"))throw new IOException("Use a complete PC ZIP snapshot from Tools > Export phone snapshot.");offerRecovery(next);return;}ArrayList<String> unresolved=new ArrayList<>();for(Iterator<String> i=pending().keys();i.hasNext();){String id=i.next();JSONObject p=pending().getJSONObject(id);JSONObject pc=rs.optJSONObject(id);if(pc!=null&&equal(pc.getJSONObject("data"),p.getJSONObject("data")))continue;unresolved.add(id);}resolve(next,unresolved,0);}

    JSONObject recoveryNext; String recoveryBase;
    void abandonRecovery(){
        if(recoveryNext!=null){String dir=recoveryNext.optString("photoDir");if(dir.matches("[a-f0-9-]{36}")&&!dir.equals(state.optString("photoDir")))deleteTree(new File(photoRoot(),dir));}
        recoveryNext=null;recoveryBase=null;importing=false;
    }
    void offerRecovery(JSONObject next)throws Exception{
        if(directToken!=null||wifi.busy())throw new IOException("Finish synchronization before replacing inventory.");
        recoveryNext=next;recoveryBase=state.toString();importing=true;
        JSONObject brand=next.optJSONObject("customization");String newName=brand==null?"My Project":brand.optString("name","My Project");
        new AlertDialog.Builder(this).setTitle("Reconnect to a restored or different inventory?")
            .setMessage("Current project: "+branding().optString("name","My Project")+"\nIncoming project: "+newName+"\nIncoming records: "+next.getJSONObject("records").length()+"\nPending phone edits: "+pending().length()+"\n\nOnly continue with a fresh ZIP exported from your trusted PC. The phone inventory will be replaced, not merged. First save a verified recovery ZIP containing your old records, pending edits, photos and artwork. Pending edits will NOT be sent to the new inventory; review them manually from that ZIP. The recovery ZIP is not encrypted. Keep it private. No pairing secrets are included.")
            .setNegativeButton("Cancel",(d,i)->abandonRecovery()).setOnCancelListener(d->abandonRecovery())
            .setPositiveButton("Save recovery & replace",(d,i)->{try{Intent intent=new Intent(Intent.ACTION_CREATE_DOCUMENT);intent.setType("application/zip");intent.putExtra(Intent.EXTRA_TITLE,"PIMS-Phone-Recovery-"+System.currentTimeMillis()+".zip");intent.addCategory(Intent.CATEGORY_OPENABLE);startActivityForResult(intent,RECOVERY_SAVE);}catch(Exception e){abandonRecovery();error(e);}}).show();
    }
    void finishRecoveryPicker(int result,Intent data){
        if(result!=RESULT_OK||data==null||data.getData()==null){abandonRecovery();return;}
        if(recoveryNext==null||recoveryBase==null){abandonRecovery();error(new IOException("Recovery interrupted. No replacement was made; import the PC ZIP again."));return;}
        final JSONObject candidate=recoveryNext; final String old=recoveryBase; final Uri dest=data.getData();
        try{
            if(!old.equals(state.toString())||directToken!=null||wifi.busy())throw new IOException("Inventory changed or synchronization started. Retry the import.");
            String dir=state.optString("photoDir", "");if(!dir.isEmpty()&&!dir.matches("[a-f0-9-]{36}"))throw new IOException("Invalid current photo folder");
            final File photos=dir.isEmpty()?null:new File(photoRoot(),dir);
            final String changes=new JSONObject().put("schema",2).put("type","pims-changes").put("inventory_id",state.getString("inventory_id")).put("changes",pending()).toString(2);
            ProgressDialog progress=ProgressDialog.show(this,"Saving phone recovery","Writing and verifying the recovery ZIP before replacement…",true,false);
            new Thread(()->{Exception problem=null;File temp=null;try{
                temp=File.createTempFile("pims-recovery-",".zip",getCacheDir());
                PhoneRecovery.write(temp,old,changes,photos);
                try(InputStream in=new FileInputStream(temp);OutputStream output=getContentResolver().openOutputStream(dest,"wt")){if(output==null)throw new IOException("Cannot open recovery destination");copyLimited(in,output,PhoneRecovery.MAX_ARCHIVE);}
                try(InputStream in=getContentResolver().openInputStream(dest)){if(in==null)throw new IOException("Cannot verify saved recovery ZIP");PhoneRecovery.verifyCopy(temp,in);}
            }catch(Exception e){problem=e;}finally{if(temp!=null)temp.delete();}
            final Exception failure=problem;runOnUiThread(()->{progress.dismiss();try{
                if(failure!=null)throw failure;
                if(isFinishing()||isDestroyed()||recoveryNext!=candidate||!old.equals(state.toString())||directToken!=null||wifi.busy())throw new IOException("Recovery saved but inventory changed or activity closed. No replacement made.");
                persist(candidate); // Only after the user-selected recovery archive is verified.
                recoveryNext=null;recoveryBase=null;importing=false;
                cleanupPhotos();updateBrand();projects();render();
                new AlertDialog.Builder(this).setTitle("Phone inventory replaced").setMessage("Recovery ZIP saved and verified. Old edits are preserved in that file, not applied to the restored PC. You can now sync with your trusted PC. If needed, use Pair Wi-Fi to scan its new QR.").setPositiveButton("OK",null).show();
            }catch(Exception e){abandonRecovery();error(e);}});},"PIMS recovery export").start();
        }catch(Exception e){abandonRecovery();error(e);}
    }
    boolean equal(Object a,Object b)throws JSONException{if(a instanceof JSONObject&&b instanceof JSONObject){JSONObject x=(JSONObject)a,y=(JSONObject)b;if(x.length()!=y.length())return false;for(Iterator<String> i=x.keys();i.hasNext();){String k=i.next();if(!y.has(k)||!equal(x.get(k),y.get(k)))return false;}return true;}if(a instanceof Number&&b instanceof Number)return ((Number)a).doubleValue()==((Number)b).doubleValue();return Objects.equals(a,b);}
    void resolve(JSONObject next,ArrayList<String> ids,int at){try{if(at==ids.size()){persist(next);cleanupPhotos();updateBrand();projects();render();Toast.makeText(this,"Inventory imported",Toast.LENGTH_SHORT).show();return;}String id=ids.get(at);JSONObject p=pending().getJSONObject(id);JSONObject pc=next.getJSONObject("records").optJSONObject(id);String name=p.getJSONObject("data").optString("name");new AlertDialog.Builder(this).setTitle("Unmatched pending edit: "+name).setMessage("PC snapshot:\n"+(pc==null?"Not present":pc.getJSONObject("data").toString(2))+"\n\nPhone edit:\n"+p.getJSONObject("data").toString(2)+"\n\nKeep phone to reapply on next sync, or accept the PC version.").setNegativeButton("Cancel import",null).setNeutralButton("Accept PC",(d,i)->resolve(next,ids,at+1)).setPositiveButton("Keep phone",(d,i)->{try{int base=pc==null?0:pc.getInt("rev");JSONObject v=p.getJSONObject("data");next.getJSONObject("pending").put(id,new JSONObject().put("base",base).put("data",v));next.getJSONObject("records").put(id,new JSONObject().put("rev",base).put("data",v));resolve(next,ids,at+1);}catch(Exception e){error(e);}}).show();}catch(Exception e){error(e);}}

    File photoRoot(){return new File(getFilesDir(),"inventory-photos");}
    void deleteTree(File f){File[] children=f.listFiles();if(children!=null)for(File child:children)deleteTree(child);f.delete();}
    void cleanupPhotos(){File[] dirs=photoRoot().listFiles();if(dirs!=null)for(File f:dirs)if(!f.getName().equals(state.optString("photoDir","")))deleteTree(f);}
    Bitmap thumbnail(String id){String dir=state.optString("photoDir","");if(!dir.matches("[a-f0-9-]{36}")||!id.matches("[A-Za-z0-9_-]{1,100}"))return null;for(String ext:new String[]{".png",".gif"}){File f=new File(new File(photoRoot(),dir),id+ext);if(!f.isFile())continue;BitmapFactory.Options o=new BitmapFactory.Options();o.inJustDecodeBounds=true;BitmapFactory.decodeFile(f.getPath(),o);if(o.outWidth<=0||o.outHeight<=0||o.outWidth>5000||o.outHeight>5000)continue;int scale=1;while(Math.max(o.outWidth,o.outHeight)/scale>256)scale*=2;o.inJustDecodeBounds=false;o.inSampleSize=scale;return BitmapFactory.decodeFile(f.getPath(),o);}return null;}
    long copyLimited(InputStream in,OutputStream out,long max)throws IOException{byte[] b=new byte[16384];long total=0;int n;while((n=in.read(b))!=-1){total+=n;if(total>max)throw new IOException("Import file exceeds limit");out.write(b,0,n);}return total;}
    void loadBundle(Uri uri){loadBundle(uri,null);}
    void loadBundle(Uri uri,String token){if(importing)return;importing=true;ProgressDialog progress=ProgressDialog.show(this,"Importing inventory","Reading records and photographs…",true,false);new Thread(()->{File staged=null;try{
        JSONObject incoming;String photoDir=null;
        try(InputStream raw=token==null?getContentResolver().openInputStream(uri):verifiedBundle(token);PushbackInputStream input=new PushbackInputStream(raw,2)){
            int a=input.read(),b=input.read();if(b!=-1)input.unread(b);if(a!=-1)input.unread(a);
            if(a=='P'&&b=='K'){
                photoDir=UUID.randomUUID().toString();staged=new File(photoRoot(),photoDir);if(!staged.mkdirs())throw new IOException("Could not create photo folder");ByteArrayOutputStream json=null;long total=0;int count=0;HashSet<String> names=new HashSet<>();
                try(ZipInputStream z=new ZipInputStream(input)){ZipEntry entry;while((entry=z.getNextEntry())!=null){String name=entry.getName();if(++count>10004||!names.add(name))throw new IOException("Invalid bundle entries");if(name.equals("snapshot.json")){json=new ByteArrayOutputStream();copyLimited(z,json,1400000);}else if(name.matches("photos/[A-Za-z0-9_-]{1,100}\\.(png|gif)")){File out=new File(staged,name.substring(7));try(FileOutputStream f=new FileOutputStream(out)){total+=copyLimited(z,f,15000000);}if(total>500000000)throw new IOException("Photo bundle too large");}else if(name.matches("branding/(logo|portrait|icon)\\.png")){File out=new File(staged,"brand-"+name.substring(9));try(FileOutputStream f=new FileOutputStream(out)){total+=copyLimited(z,f,5000000);}if(total>500000000)throw new IOException("Bundle too large");}else throw new IOException("Unexpected ZIP entry: "+name);z.closeEntry();}}
                if(json==null)throw new IOException("Snapshot missing");incoming=obj(json.toString("UTF-8"));
            }else{ByteArrayOutputStream bytes=new ByteArrayOutputStream();copyLimited(input,bytes,1400000);incoming=obj(bytes.toString("UTF-8"));}
        }
        final String dir=photoDir;final File pendingDir=staged;runOnUiThread(()->{progress.dismiss();importing=false;try{if(token==null){if(directToken!=null||wifi.busy())throw new IOException("Finish synchronization before importing.");importSnapshot(incoming,dir);}else applyDirect(token,incoming,dir);}catch(Exception e){if(pendingDir!=null&&!pendingDir.getName().equals(state.optString("photoDir")))deleteTree(pendingDir);if(token==null)error(e);else failDirect(token,e);}});
    }catch(Exception e){if(staged!=null)deleteTree(staged);runOnUiThread(()->{progress.dismiss();importing=false;if(token==null)error(e);else failDirect(token,e);});}}).start();}
    void receive(JSONObject r,int rev,double outstanding){EditText quantity=new EditText(this);quantity.setInputType(8194);quantity.setText(fmt(outstanding));AlertDialog d=new AlertDialog.Builder(this).setTitle("Mark received: "+r.optString("name")).setMessage("Quantity arriving in this delivery (maximum "+fmt(outstanding)+")").setView(quantity).setNegativeButton("Cancel",null).setPositiveButton("Save",null).create();d.setOnShowListener(x->d.getButton(-1).setOnClickListener(v->{try{Object val=parse(quantity.getText().toString().trim());if(!(val instanceof Number))throw new Exception("Enter quantity");double q=((Number)val).doubleValue();if(q<=0||q>outstanding)throw new Exception("Quantity must be greater than zero and no more than outstanding");JSONObject next=obj(r.toString());next.put("received",Math.min(n(r,"purchased"),n(r,"received")+q));validate(next);saveEdit(next,rev,d);}catch(Exception e){error(e);}}));d.show();}

    // Private, app-owned transport directory. No new permission, exported component, or network listener.
    final Handler syncHandler=new Handler(Looper.getMainLooper());
    volatile String directToken=null; String directExpectedId=null; JSONObject directBase=null; long directDeadline=0; ProgressDialog directDialog=null;
    File syncRoot(){return new File(getFilesDir(),"direct-sync");}
    File syncFile(String name){return new File(syncRoot(),name);}
    JSONObject readSmall(File f)throws Exception{try(InputStream in=new FileInputStream(f);ByteArrayOutputStream out=new ByteArrayOutputStream()){copyLimited(in,out,2000000);return obj(out.toString("UTF-8"));}}
    void writeSync(String name,JSONObject value)throws Exception{
        File f=syncFile(name),tmp=syncFile(name+".phone-tmp");
        try(FileOutputStream out=new FileOutputStream(tmp)){out.write(value.toString().getBytes(StandardCharsets.UTF_8));out.getFD().sync();}
        if(!tmp.renameTo(f))throw new IOException("Could not save USB response");
    }
    final Runnable syncTick=new Runnable(){public void run(){try{pollDirect();if(wifi!=null)wifi.pulse();}catch(Exception e){if(directToken!=null)failDirect(directToken,e);}finally{syncHandler.postDelayed(this,700);}}};
    @Override protected void onResume(){super.onResume();if(wifi!=null)wifi.resume();syncHandler.removeCallbacks(syncTick);syncHandler.post(syncTick);}
    @Override protected void onPause(){syncHandler.removeCallbacks(syncTick);if(wifi!=null)wifi.pause();super.onPause();}
    @Override protected void onDestroy(){syncHandler.removeCallbacks(syncTick);super.onDestroy();}
    void releaseDirect(String token){
        if(!token.equals(directToken))return;
        if(directDialog!=null){directDialog.dismiss();directDialog=null;}
        directToken=null;directExpectedId=null;directBase=null;
        syncFile(token+".bundle.zip").delete();syncFile(token+".apply.json").delete();syncFile(token+".cancel").delete();
    }
    void failDirect(String token,Exception e){
        try{writeSync(token+".ack.json",new JSONObject().put("token",token).put("error",e.getMessage()==null?e.toString():e.getMessage()));}catch(Exception ignored){}
        releaseDirect(token);
    }
    void pollDirect()throws Exception{
        if(state==null||importing||!syncRoot().isDirectory())return;
        if(directToken!=null){
            String token=directToken;
            if(syncFile(token+".cancel").exists()||SystemClock.elapsedRealtime()>directDeadline){releaseDirect(token);return;}
            if(syncFile(token+".apply.json").isFile()){
                File bundle=syncFile(token+".bundle.zip");if(!bundle.isFile()){failDirect(token,new IOException("USB bundle missing"));return;}
                loadBundle(Uri.fromFile(bundle),token);
            }
            return;
        }
        File[] old=syncRoot().listFiles();if(old!=null)for(File f:old)if(f.getName().matches("[a-f0-9]{32}\\.(changes\\.json|ack\\.json|bundle\\.zip|apply\\.json|cancel)(\\.tmp|\\.phone-tmp)?")&&System.currentTimeMillis()-f.lastModified()>86400000L)f.delete();
        File request=syncFile("request.json");
        if(!request.isFile())return;
        JSONObject req=readSmall(request);request.delete();String token=req.optString("token");
        if(!token.matches("[a-f0-9]{32}"))return;
        if(syncFile(token+".cancel").exists()){syncFile(token+".cancel").delete();return;}
        String existing=state.optString("inventory_id"),requested=req.optString("inventory_id");
        boolean initial=existing.isEmpty()&&records().length()==0&&pending().length()==0&&req.optBoolean("allow_initial")&&requested.matches("[a-f0-9]{32}");
        if(!initial&&(existing.isEmpty()||!existing.equals(requested))){
            writeSync(token+".changes.json",new JSONObject().put("token",token).put("error",existing.isEmpty()&&records().length()==0&&pending().length()==0?"Phone inventory is empty. Confirm initialization on the PC or import the correct inventory manually.":"Phone belongs to a different PC inventory. No changes applied. If you restored the PC, export a fresh PC phone snapshot and use Import inventory + photos on the phone to save a recovery copy and reconnect."));return;
        }
        directToken=token;directExpectedId=requested;directBase=obj(state.toString());directDeadline=SystemClock.elapsedRealtime()+300000;
        directDialog=ProgressDialog.show(this,"Inventory synchronization","Exchanging inventory with your PC…",true,false);
        JSONObject pkg=new JSONObject().put("schema",2).put("type","pims-changes").put("inventory_id",requested).put("changes",pending());
        writeSync(token+".changes.json",new JSONObject().put("token",token).put("package",pkg));
    }
    InputStream verifiedBundle(String token)throws Exception{
        JSONObject meta=readSmall(syncFile(token+".apply.json"));String expected=meta.optString("sha256");
        if(!token.equals(meta.optString("token"))||!expected.matches("[a-f0-9]{64}"))throw new IOException("Invalid USB bundle metadata");
        File bundle=syncFile(token+".bundle.zip");MessageDigest md=MessageDigest.getInstance("SHA-256");
        try(InputStream in=new FileInputStream(bundle)){byte[] b=new byte[65536];int n;long total=0;while((n=in.read(b))!=-1){total+=n;if(total>520000000)throw new IOException("USB bundle too large");md.update(b,0,n);}}
        StringBuilder hash=new StringBuilder();for(byte b:md.digest())hash.append(String.format(Locale.ROOT,"%02x",b&255));
        if(!hash.toString().equals(expected))throw new IOException("USB bundle checksum mismatch; retry synchronization");
        return new FileInputStream(bundle);
    }
    void applyDirect(String token,JSONObject incoming,String photoDir)throws Exception{
        if(!token.equals(directToken)||directBase==null||!equal(state,directBase)||syncFile(token+".cancel").exists())throw new IOException("Phone inventory changed or sync was cancelled; retry");
        if(incoming.optInt("schema")!=2||!incoming.optString("type").equals("pims-snapshot")||!Objects.equals(directExpectedId,incoming.optString("inventory_id"))||photoDir==null)throw new IOException("Invalid USB inventory snapshot");
        JSONObject rs=incoming.getJSONObject("records");
        for(Iterator<String> i=rs.keys();i.hasNext();){String id=i.next();JSONObject v=rs.getJSONObject(id);if(v.getInt("rev")<1||!id.equals(v.getJSONObject("data").getString("id")))throw new IOException("Invalid record");validate(v.getJSONObject("data"));}
        for(Iterator<String> i=pending().keys();i.hasNext();){String id=i.next();JSONObject p=pending().getJSONObject(id),pc=rs.optJSONObject(id);if(pc==null||!equal(pc.getJSONObject("data"),p.getJSONObject("data")))throw new IOException("A phone edit was not accepted by the PC; pending edits retained");}
        JSONObject next=new JSONObject().put("inventory_id",incoming.getString("inventory_id")).put("records",rs).put("pending",new JSONObject()).put("customization",incoming.optJSONObject("customization")).put("photoDir",photoDir);
        persist(next); // Only this call clears pending edits, after the full snapshot passes validation.
        writeSync(token+".ack.json",new JSONObject().put("token",token).put("status","ok").put("records",rs.length()).put("pending",0));
        releaseDirect(token);cleanupPhotos();updateBrand();projects();render();Toast.makeText(this,"Inventory sync complete",Toast.LENGTH_SHORT).show();
    }

}
