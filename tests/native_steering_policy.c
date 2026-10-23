#include "steering_policy.h"
#include <math.h>
int main(void) {
 FpSteering rows[3]={{77,100,41,28},{77,200,55,49},{88,300,35,27}},out={0};
 if(!fp_lookup(rows,3,77,200,&out)||out.maximum!=55)return 1;
 if(!fp_lookup(rows,3,77,100,&out)||out.filtered!=28)return 2;
 if(fp_lookup(rows,3,77,300,&out)||fp_lookup(rows,3,999,200,&out))return 3;
 rows[2]=rows[1];if(fp_lookup(rows,3,77,200,&out))return 4;
 rows[0].maximum=NAN;if(fp_valid(rows[0]))return 5;
 rows[0].maximum=91;if(fp_valid(rows[0]))return 6;
 rows[0].maximum=0;if(fp_valid(rows[0]))return 7;
 FpSteeringMap map={.magic={'F','P','S','T','E','E','R','1'},.count=2,.records={{77,100,41,28},{77,200,55,49}}};
 if(!fp_map_valid(&map,44)||fp_map_valid(&map,43))return 8;
 map.count=65;if(fp_map_valid(&map,1052))return 9;
 map.count=2;map.records[1]=map.records[0];if(fp_map_valid(&map,44))return 10;
 return 0;
}
