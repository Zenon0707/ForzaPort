#ifndef FORZAPORT_RETENTION_POLICY_H
#define FORZAPORT_RETENTION_POLICY_H
static inline float forzaport_retention_scale(int engine,int part,float throttle,int mode,float state,float step) {
 return engine==3759&&part==12000015&&throttle>=0.0f&&throttle<=0.05f&&mode==1&&state>0.0f&&state<1000000.0f&&step>0.0f&&step<0.1f?4.0f:1.0f;
}
#endif
