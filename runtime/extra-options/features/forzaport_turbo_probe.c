/* Experimental per-part spool retention and per-definition steering synchronization. */
#include "features.h"
#include "support.h"
#include "logging.h"
#include "forzaport_retention_policy.h"
typedef struct { char storage[16]; size_t length,capacity; } ProbeString;
typedef struct { void *address; int part,engine; float elapsed; void *definition; float steer_max,steer_filtered; } ProbeEntry;
typedef void (*TurboLoader)(void *,void **,void **,void **);
typedef void (*PhysicsLoader)(void *,const void *);
typedef void (*TurboUpdate)(void *,float);
static unsigned char *probe_image;
static ProbeEntry definitions[64],objects[64];
static unsigned next_definition,next_object,samples,steering_corrections;
static volatile LONG probe_lock;
static uintptr_t method(void *row,unsigned offset) {
 void *vt=NULL;uintptr_t f=0;
 if(!memory_read_pointer(row,&vt)||!memory_read((unsigned char *)vt+offset,&f,sizeof(f)))return 0;
 return f>(uintptr_t)probe_image+0x1000&&f<(uintptr_t)probe_image+0x1dcc000?f:0;
}
static int integer(void *row,const ProbeString *name) {
 uintptr_t f=method(row,0xa0);
 return f?((int (*)(void *,unsigned,const ProbeString *,int))f)(row,0,name,-1):-1;
}
static void selected(void *output,void **single,void **twin,void **quad) {
 static const ProbeString id={.storage="Id",.length=2,.capacity=15};
 static const ProbeString eng={.storage="EngineID",.length=8,.capacity=15};
 void **refs[3]={single,twin,quad};int part=-1,engine=-1;
 for(unsigned i=0;i<3;i++) {
  void *row=NULL;uintptr_t valid=0;
  if(memory_read_pointer(refs[i],&row)&&(valid=method(row,0x148))&&((int (*)(void *))valid)(row)==1) {
   part=integer(row,&id);engine=integer(row,&eng);
  }
 }
 ((TurboLoader)(probe_image+0x10648c0))(output,single,twin,quad);
 if(InterlockedCompareExchange(&probe_lock,1,0)==0) {
  void *definition=(unsigned char *)output-0x9a4;unsigned slot=64;
  for(unsigned i=0;i<64;i++)if(definitions[i].address==definition){slot=i;break;}
  if(slot==64)slot=next_definition++%64;
  if(definitions[slot].address!=definition)definitions[slot]=(ProbeEntry){0};
  definitions[slot].address=definition;definitions[slot].part=part;definitions[slot].engine=engine;
  InterlockedExchange(&probe_lock,0);
 }
}
static void initialized(void *output,const void *definition) {
 ProbeEntry entry={.address=output,.part=-1,.engine=-1,.definition=(void *)definition};
 if(InterlockedCompareExchange(&probe_lock,1,0)==0) {
  for(unsigned i=0;i<64;i++)if(definitions[i].address==definition){entry.part=definitions[i].part;entry.engine=definitions[i].engine;entry.steer_max=definitions[i].steer_max;entry.steer_filtered=definitions[i].steer_filtered;break;}
  InterlockedExchange(&probe_lock,0);
 }
 ((PhysicsLoader)(probe_image+0x12e0a50))(output,definition);
 if(InterlockedCompareExchange(&probe_lock,1,0)==0) {
  unsigned slot=64;
  for(unsigned i=0;i<64;i++)if(objects[i].address==output){slot=i;break;}
  if(slot==64)slot=next_object++%64;
  objects[slot]=entry;
  InterlockedExchange(&probe_lock,0);
 }
}
static char *append(char *p,const char *s){while(*s)*p++=*s++;return p;}
static char *number(char *p,int n){char tmp[16];unsigned i=0;unsigned v=n<0?(unsigned)(-(int64_t)n):(unsigned)n;if(n<0)*p++='-';do{tmp[i++]=(char)('0'+v%10);v/=10;}while(v);while(i)*p++=tmp[--i];return p;}
static int read_float(void *object,unsigned offset,float *value) {
 return memory_read((unsigned char *)object+offset,value,sizeof(*value))&&float_is_finite(*value)&&*value>-1000000&&*value<1000000;
}
void forzaport_steering_selection(void *definition,int ordinal,int part) {
 if(InterlockedCompareExchange(&probe_lock,1,0)!=0)return;
 unsigned slot=64;
 for(unsigned i=0;i<64;i++)if(definitions[i].address==definition){slot=i;break;}
 if(slot==64){slot=next_definition++%64;definitions[slot]=(ProbeEntry){.address=definition};}
 int owned=ordinal==3629&&part>=2501005&&part<=2501009;
 definitions[slot].steer_max=owned?(part==2501009?50.0f:42.0f):0;
 definitions[slot].steer_filtered=owned?(part==2501009?50.0f:29.0f):0;
 InterlockedExchange(&probe_lock,0);
}
static void updated(void *object,float step) {
 ProbeEntry active={0};
 if(InterlockedCompareExchange(&probe_lock,1,0)==0) {
  for(unsigned i=0;i<64;i++)if(objects[i].address==object){
   active=objects[i];
   for(unsigned j=0;j<64;j++)if(definitions[j].address==active.definition){active.steer_max=definitions[j].steer_max;active.steer_filtered=definitions[j].steer_filtered;break;}
   break;
  }
  InterlockedExchange(&probe_lock,0);
 }
 if(active.steer_max>0) {
  float limits[2];unsigned char *dst=(unsigned char *)object+0x385c;
  if(memory_read(dst,limits,sizeof(limits))&&memory_is_writable(dst,sizeof(limits))&&
     (limits[0]==42.0f||limits[0]==50.0f)&&(limits[1]==29.0f||limits[1]==50.0f)&&
     (limits[0]!=active.steer_max||limits[1]!=active.steer_filtered)) {
   float desired[2]={active.steer_max,active.steer_filtered};memory_copy(dst,desired,sizeof(desired));
   if(steering_corrections<16){steering_corrections++;log_append("FORZAPORT STEERING: synchronized active driving limits to selected suspension.\r\n");}
  }
 }
 float inertia=0,throttle=0,state=0;int mode=0;int retain=0;
 if(active.engine==3759&&active.part==12000015&&float_is_finite(step)&&step>0&&step<0.1f&&
    read_float(object,0xdc8,&inertia)&&inertia>0&&inertia<10&&
    read_float(object,0x1530,&throttle)&&throttle>=0&&throttle<=0.05f&&
    read_float(object,0x508,&state)&&state>0&&
    memory_read((unsigned char *)object+0x514,&mode,sizeof(mode))&&mode==1&&
    forzaport_retention_scale(active.engine,active.part,throttle,mode,state,step)==4.0f&&
    memory_is_writable((unsigned char *)object+0xdc8,sizeof(float))) {
  float retained=inertia*4.0f;memory_copy((unsigned char *)object+0xdc8,&retained,sizeof(retained));retain=1;
 }
 ((TurboUpdate)(probe_image+0x12f39d0))(object,step);
 if(retain)memory_copy((unsigned char *)object+0xdc8,&inertia,sizeof(inertia));
 if(!float_is_finite(step)||step<=0||step>1||InterlockedCompareExchange(&probe_lock,1,0)!=0)return;
 ProbeEntry entry={0};int emit=0;
 for(unsigned i=0;i<64;i++)if(objects[i].address==object&&objects[i].engine==3759) {
  objects[i].elapsed+=step;
  if(objects[i].elapsed>=0.25f&&samples<240){objects[i].elapsed=0;entry=objects[i];samples++;emit=1;}
  break;
 }
 InterlockedExchange(&probe_lock,0);
 if(!emit)return;
 float derivative,boost;
 if(!read_float(object,0x1530,&throttle)||!read_float(object,0x508,&state)||!read_float(object,0x50c,&derivative)||!read_float(object,0x510,&boost)||!read_float(object,0xdc8,&inertia)||!memory_read((unsigned char *)object+0x514,&mode,sizeof(mode)))return;
 char line[384],*p=line;
 p=append(p,"FORZAPORT TURBO TEST2 part=");p=number(p,entry.part);
 p=append(p," engine=");p=number(p,entry.engine);
 p=append(p," throttle_x1000=");p=number(p,(int)(throttle*1000));
 p=append(p," mode=");p=number(p,mode);
 p=append(p," state_x1000=");p=number(p,(int)(state*1000));
 p=append(p," derivative_x1000=");p=number(p,(int)(derivative*1000));
 p=append(p," boost_x1000=");p=number(p,(int)(boost*1000));
 p=append(p," inertia_x1000=");p=number(p,(int)(inertia*1000));
 p=append(p," retention=");p=number(p,retain);
 p=append(p," steer_max=");p=number(p,(int)active.steer_max);
 p=append(p," steer_filtered=");p=number(p,(int)active.steer_filtered);
 p=append(p," step_us=");p=number(p,(int)(step*1000000));
 p=append(p,"\r\n");*p=0;log_append(line);
}

PatchDefinition forzaport_turbo_probe_patches[7];
static unsigned char thunks[3][12];
static const unsigned char padding[12]={0xcc,0xcc,0xcc,0xcc,0xcc,0xcc,0xcc,0xcc,0xcc,0xcc,0xcc,0xcc};
static const unsigned char call_0_before[5]={0xe8,0x9a,0x73,0x00,0x00};
static const unsigned char call_0_after[5]={0xe8,0xac,0x3b,0x28,0x00};
static const unsigned char *const accepted_call_0[]={call_0_before,call_0_after};
static const unsigned char call_1_before[5]={0xe8,0x1c,0xf9,0xff,0xff};
static const unsigned char call_1_after[5]={0xe8,0x7e,0x01,0x00,0x00};
static const unsigned char *const accepted_call_1[]={call_1_before,call_1_after};
static const unsigned char call_2_before[5]={0xe8,0x0a,0xf9,0xff,0xff};
static const unsigned char call_2_after[5]={0xe8,0x6c,0x01,0x00,0x00};
static const unsigned char *const accepted_call_2[]={call_2_before,call_2_after};
static const unsigned char call_3_before[5]={0xe8,0x63,0x04,0x02,0x00};
static const unsigned char call_3_after[5]={0xe8,0xb7,0x06,0x02,0x00};
static const unsigned char *const accepted_call_3[]={call_3_before,call_3_after};
static const unsigned char *const accepted_thunk_0[]={padding,thunks[0]};
static const unsigned char *const accepted_thunk_1[]={padding,thunks[1]};
static const unsigned char *const accepted_thunk_2[]={padding,thunks[2]};
void forzaport_turbo_probe_prepare(unsigned char *image) {
 probe_image=image;
 const uintptr_t callbacks[3]={(uintptr_t)selected,(uintptr_t)initialized,(uintptr_t)updated};
 const unsigned char jump[12]={0x48,0xb8,0,0,0,0,0,0,0,0,0xff,0xe0};
 for(unsigned i=0;i<3;i++){memory_copy(thunks[i],jump,12);memory_copy(thunks[i]+2,&callbacks[i],8);}
 forzaport_turbo_probe_patches[0]=(PatchDefinition){0x12e10d2,0,12,GROUP_AERO_TUNING,"turbo_probe_thunk_0",padding,thunks[0],thunks[0],accepted_thunk_0,2};
 forzaport_turbo_probe_patches[1]=(PatchDefinition){0x12e12b2,0,12,GROUP_AERO_TUNING,"turbo_probe_thunk_1",padding,thunks[1],thunks[1],accepted_thunk_1,2};
 forzaport_turbo_probe_patches[2]=(PatchDefinition){0x12f3c24,0,12,GROUP_AERO_TUNING,"turbo_probe_thunk_2",padding,thunks[2],thunks[2],accepted_thunk_2,2};
 forzaport_turbo_probe_patches[3]=(PatchDefinition){0x105d521,0,5,GROUP_AERO_TUNING,"turbo_probe_call_0",call_0_before,call_0_after,call_0_after,accepted_call_0,2};
 forzaport_turbo_probe_patches[4]=(PatchDefinition){0x12e112f,0,5,GROUP_AERO_TUNING,"turbo_probe_call_1",call_1_before,call_1_after,call_1_after,accepted_call_1,2};
 forzaport_turbo_probe_patches[5]=(PatchDefinition){0x12e1141,0,5,GROUP_AERO_TUNING,"turbo_probe_call_2",call_2_before,call_2_after,call_2_after,accepted_call_2,2};
 forzaport_turbo_probe_patches[6]=(PatchDefinition){0x12d3568,0,5,GROUP_AERO_TUNING,"turbo_probe_call_3",call_3_before,call_3_after,call_3_after,accepted_call_3,2};
 log_append("FORZAPORT TURBO TEST2: per-part off-throttle retention; live steering synchronization; capped at240 samples.\r\n");
}
