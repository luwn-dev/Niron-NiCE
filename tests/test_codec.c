/* SPDX-License-Identifier: Apache-2.0 */
#include "niron_nice.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define CHECK(x) do { if (!(x)) { fprintf(stderr,"failure line %d\n",__LINE__); exit(1); } } while (0)
static uint8_t input[43690],frame[46430],out[43690],other[46430];
static uint32_t rng=1234567;
static uint32_t random32(void) { rng^=rng<<13; rng^=rng>>17; rng^=rng<<5; return rng; }
static void check(size_t n,unsigned mask) {
    size_t bound=0,k=0,size=0,count=0,w=0;
    unsigned mode=99;
    CHECK(niron_nice_bound(n,&bound)==0 && bound<=sizeof frame);
    int status=niron_nice_plan(input,2*n,mask,&mode,&size);
    if (status==3) { CHECK(mask==1); return; }
    CHECK(status==0);
    memset(frame,0xa5,sizeof frame);
    CHECK(niron_nice_encode(input,2*n,mask,frame,size-1,&k)==3 && k==0 && frame[0]==0xa5);
    CHECK(niron_nice_encode(input,2*n,mask,frame,sizeof frame,&k)==0 && k==size && frame[0]==mode);
    if(k<sizeof frame) CHECK(frame[k]==0xa5);
    CHECK(niron_nice_validate(frame,k,&count)==0 && count==n);
    memset(out,0xa5,sizeof out);
    if(n) CHECK(niron_nice_decode(frame,k,out,2*n-1,&w)==3 && w==0 && out[0]==0xa5);
    CHECK(niron_nice_decode(frame,k,out,sizeof out,&w)==0 && w==2*n && !memcmp(input,out,w));
    if(w<sizeof out) CHECK(out[w]==0xa5);
    if(k>9) {
        memset(out,0xa5,sizeof out); w=123;
        CHECK(niron_nice_decode(frame,k-1,out,sizeof out,&w)==2 && w==123 && out[0]==0xa5);
    }
    if(k<sizeof frame) {
        frame[k]=0;
        CHECK(niron_nice_validate(frame,k+1,&count)==2);
    }
    CHECK(niron_nice_encode(input,2*n,mask,other,sizeof other,&size)==0 && size==k && !memcmp(frame,other,k));
}
int main(void) {
    /* Independent small known vector (B5 rank=1*21+20=41). */
    uint8_t known[]={4,2,0,0,0,0,0,0,0,42,255,0,0,0,41,0,0};
    size_t w=0;
    CHECK(niron_nice_decode(known,sizeof known,out,sizeof out,&w)==0 && w==4);
    CHECK(out[0]==42 && out[1]==1 && out[2]==255 && out[3]==20);
    CHECK(niron_nice_encode(out,4,16,frame,sizeof frame,&w)==0 && w==sizeof known && !memcmp(known,frame,w));
    known[13]=1; CHECK(niron_nice_validate(known,sizeof known,&w)==2); known[13]=0;
    known[15]=0xff; known[16]=0xff; CHECK(niron_nice_validate(known,sizeof known,&w)==2);
    for (unsigned offset=0;offset<8;++offset) {
        /* Nine-bit records advance the starting bit by one. */
        size_t count=(size_t)offset+1,length=0;
        memset(input,0,2*count);
        input[2*offset]=255;
        input[2*offset+1]=20;
        CHECK(niron_nice_encode(input,2*count,4,frame,sizeof frame,&length)==0);
        CHECK(niron_nice_decode(frame,length,out,sizeof out,&w)==0);
        CHECK(w==2*count && !memcmp(input,out,w));
        for (size_t end=9;end<length;++end) {
            out[0]=0xa5;
            w=123;
            CHECK(niron_nice_decode(frame,end,out,sizeof out,&w)==2 && w==123 && out[0]==0xa5);
        }
        if ((9u*offset+14u)%8u) {
            frame[length-1]|=0x80u;
            out[0]=0xa5;
            w=123;
            CHECK(niron_nice_decode(frame,length,out,sizeof out,&w)==2 && w==123 && out[0]==0xa5);
        }
    }
    for(size_t n=0;n<300;++n) {
        for(size_t i=0;i<n;++i) { input[2*i]=(uint8_t)random32(); input[2*i+1]=(uint8_t)(random32()%21); }
        for(unsigned m=1;m<=31;++m) check(n,m);
        for(size_t i=0;i<n;++i) input[2*i+1]=0;
        check(n,31); check(n,1);
    }
    for(size_t i=0;i<NIRON_NICE_MAX_RECORDS;++i) {
        input[2*i]=(uint8_t)random32();
        input[2*i+1]=(i/256)%2 ? 20 : 0;
    }
    check(NIRON_NICE_MAX_RECORDS,31);
    CHECK(frame[0]==5);
    for(unsigned m=2;m<=16;m*=2) check(NIRON_NICE_MAX_RECORDS,m);
    for(size_t i=0;i<10000;++i) {
        size_t len=random32()%sizeof frame;
        for(size_t j=0;j<32 && j<len;++j) frame[j]=(uint8_t)random32();
        size_t n=0;
        if(niron_nice_validate(frame,len,&n)==0) {
            CHECK(niron_nice_decode(frame,len,out,sizeof out,&w)==0 && w==2*n);
        }
    }
    input[1]=21; w=321;
    CHECK(niron_nice_encode(input,2,31,frame,sizeof frame,&w)==2 && w==321);
    CHECK(niron_nice_bound(NIRON_NICE_MAX_RECORDS+1,&w)==3);
    puts("Niron-NiCE: checked A0/A2 formats, capacities, canonical tails, block selection and round trips");
    return 0;
}
