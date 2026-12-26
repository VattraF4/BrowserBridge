#include <stdio.h>
/* bf_check.c: template, brute force printable inputs against a hash checker; the last char is solved, not looped */
int main(){unsigned K[4]={0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5};int n=0;
for(int a=32;a<127;a++){unsigned xa=(K[0]*31+a)^K[0];
for(int b=32;b<127;b++){unsigned xb=(xa*31+b)^K[1];
for(int c=32;c<127;c++){unsigned xc=(xb*31+c)^K[2];
for(int d=32;d<127;d++){unsigned xd=(xc*31+d)^K[3];
for(int e=32;e<127;e++){unsigned xe=(xd*31+e)^K[0];
unsigned f=(0x1234^K[1])-xe*31;
if(f>=32&&f<127){printf("%c%c%c%c%c%c\n",a,b,c,d,e,f);if(++n>=3)return 0;}}}}}}return 0;}
