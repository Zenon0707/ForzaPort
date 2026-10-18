/* Selection-dependent Yaris steering limits, including explicit restoration. */
#include "features.h"
#include "support.h"
#include "logging.h"

typedef struct { char storage[16]; size_t length,capacity; } DriftString;
typedef void (*DriftLoad)(void *,void **,void **);
typedef int (*DriftReadInt)(void *,unsigned,const DriftString *,int);
static unsigned char *drift_image;

static int column(void *row,const DriftString *name) {
 void *vtable=NULL;uintptr_t method=0;
 if(!memory_read_pointer(row,&vtable)||!memory_read((unsigned char *)vtable+0xa0,&method,sizeof(method))||method<(uintptr_t)drift_image+0x1000||method>=(uintptr_t)drift_image+0x1dcc000)return -1;
 return ((DriftReadInt)method)(row,0,name,-1);
}
static void drift_load(void *output,void **part,void **database) {
 void *row=NULL;int id=-1,ordinal=-1;
 static const DriftString id_name={.storage="Id",.length=2,.capacity=15};
 static const DriftString ordinal_name={.storage="Ordinal",.length=7,.capacity=15};
 if(part&&memory_read_pointer(part,&row)){id=column(row,&id_name);ordinal=column(row,&ordinal_name);}
 ((DriftLoad)(drift_image+0x10613f0))(output,part,database);
 /* This call site embeds suspension at vehicle+0x324 and steering at vehicle+0x5c.
    Both offsets and both native stores are established by offline disassembly;
    live object lifetime/upgrade refresh still requires validation. */
 forzaport_steering_selection((unsigned char *)output-0x324,ordinal,id);
 if(ordinal!=3629||id<2501005||id>2501009)return;
 unsigned char *steering=(unsigned char *)output-0x2c8;
 float before[2];
 if(!memory_read(steering,before,sizeof(before))||!float_is_finite(before[0])||!float_is_finite(before[1])||before[0]<=0.0f||before[0]>90.0f||before[1]<=0.0f||before[1]>90.0f||!memory_is_writable(steering,sizeof(before)))return;
 const int drift=id==2501009;
 const float angles[2]={drift?50.0f:42.0f,drift?50.0f:29.0f};
 memory_copy(steering,angles,sizeof(angles));
 log_append(drift?"FORZAPORT DRIFT: selected drift; steering 50/50 applied.\r\n":"FORZAPORT DRIFT: selected non-drift; steering 42/29 restored.\r\n");
}
static unsigned char drift_thunk[12];
static const unsigned char drift_padding[12]={0xcc,0xcc,0xcc,0xcc,0xcc,0xcc,0xcc,0xcc,0xcc,0xcc,0xcc,0xcc};
static const unsigned char drift_call_before[5]={0xe8,0x45,0x9c,0x00,0x00};
static const unsigned char drift_call_after[5]={0xe8,0x59,0xa0,0x00,0x00};
static const unsigned char *const drift_accepted_thunk[]={drift_padding,drift_thunk};
static const unsigned char *const drift_accepted_call[]={drift_call_before,drift_call_after};
PatchDefinition forzaport_drift_patches[2];
void forzaport_drift_prepare(unsigned char *image) {
 drift_image=image;
 const unsigned char jump[12]={0x48,0xb8,0,0,0,0,0,0,0,0,0xff,0xe0};uintptr_t callback=(uintptr_t)drift_load;
 memory_copy(drift_thunk,jump,sizeof(jump));memory_copy(drift_thunk+2,&callback,sizeof(callback));
 forzaport_drift_patches[0]=(PatchDefinition){0x1061804,0,12,GROUP_AERO_TUNING,"forzaport_drift_thunk",drift_padding,drift_thunk,drift_thunk,drift_accepted_thunk,2};
 forzaport_drift_patches[1]=(PatchDefinition){0x10577a6,0,5,GROUP_AERO_TUNING,"forzaport_drift_load",drift_call_before,drift_call_after,drift_call_after,drift_accepted_call,2};
}
