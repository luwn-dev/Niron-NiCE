/* SPDX-License-Identifier: Apache-2.0 */
#include "niron_nice.h"

static size_t min_size(size_t a, size_t b) { return a < b ? a : b; }

static size_t payload_size(unsigned mode, size_t n, size_t s) {
    switch (mode) {
    case 0: return s ? SIZE_MAX : n;
    case 1: return 2*n;
    case 2: return (9*n+5*s+7)/8;
    case 3: return n+(n+7)/8+s;
    case 4: return 8*((n+4)/5);
    default: return SIZE_MAX;
    }
}

static size_t markers(const uint8_t *src, size_t n) {
    size_t s=0;
    for (size_t i=0;i<n;++i) s += src[2*i+1]!=0;
    return s;
}

static size_t choose(size_t n, size_t s, unsigned mask, unsigned *mode) {
    size_t best=SIZE_MAX;
    for (unsigned m=0;m<5;++m) {
        size_t k=payload_size(m,n,s);
        if ((mask & (1u<<m)) && k<best) { best=k; *mode=m; }
    }
    return best;
}

int niron_nice_bound(size_t n, size_t *bytes) {
    if (!bytes) return NIRON_NICE_INVALID;
    if (n>NIRON_NICE_MAX_RECORDS) return NIRON_NICE_LIMIT;
    *bytes=9+2*n+(n+7)/8; /* worst allowed global frame */
    return 0;
}

int niron_nice_plan(const uint8_t *src, size_t len, unsigned mask,
                    unsigned *mode, size_t *bytes) {
    if ((!src && len) || !mode || !bytes || (len&1) || !mask || mask>31)
        return NIRON_NICE_INVALID;
    size_t n=len/2,s=0;
    if (n>NIRON_NICE_MAX_RECORDS) return NIRON_NICE_LIMIT;
    for (size_t i=0;i<n;++i) {
        unsigned r=src[2*i+1];
        if (r>20) return NIRON_NICE_INVALID;
        s+=r!=0;
    }
    unsigned selected=0;
    size_t global=choose(n,s,mask,&selected);
    if (global==SIZE_MAX) return NIRON_NICE_LIMIT;
    size_t blocked=0;
    for (size_t i=0;i<n;i+=256) {
        unsigned m=0;
        size_t k=min_size(n-i,256);
        size_t b=choose(k,markers(src+2*i,k),mask,&m);
        if (b==SIZE_MAX) return NIRON_NICE_LIMIT;
        blocked+=1+b;
    }
    if (n && blocked<global) { selected=5; global=blocked; }
    *mode=selected;
    *bytes=9+global;
    return 0;
}

static size_t put_payload(const uint8_t *src,size_t n,unsigned mode,uint8_t *dst) {
    size_t pos=0;
    if (mode==0 || mode==1) {
        size_t stride=mode==0 ? 2 : 1;
        size_t total=mode==0 ? n : 2*n;
        for (size_t i=0;i<total;++i) dst[pos++]=src[stride*i];
    } else if (mode==2) {
        uint32_t acc=0;
        unsigned bits=0;
        for (size_t i=0;i<n;++i) {
            unsigned v=src[2*i],r=src[2*i+1];
            unsigned x=r ? (v<<6)|(r<<1)|1u : v<<1;
            acc|=(uint32_t)x<<bits;
            bits+=r ? 14u : 9u;
            while (bits>=8) { dst[pos++]=(uint8_t)acc; acc>>=8; bits-=8; }
        }
        if (bits) dst[pos++]=(uint8_t)acc;
    } else if (mode==3) {
        for (size_t i=0;i<n;i+=8) {
            size_t k=min_size(n-i,8),flag_pos=pos++;
            unsigned flags=0;
            for (size_t j=0;j<k;++j) {
                dst[pos++]=src[2*(i+j)];
                flags|=(unsigned)(src[2*(i+j)+1]!=0)<<j;
            }
            dst[flag_pos]=(uint8_t)flags;
            for (size_t j=0;j<k;++j) {
                unsigned r=src[2*(i+j)+1];
                if (r) dst[pos++]=(uint8_t)r;
            }
        }
    } else {
        for (size_t i=0;i<n;i+=5) {
            size_t k=min_size(n-i,5);
            uint32_t rank=0;
            for (size_t j=0;j<5;++j) {
                dst[pos++]=j<k ? src[2*(i+j)] : 0;
                if (j<k) rank=rank*21u+src[2*(i+j)+1];
            }
            for (unsigned j=0;j<3;++j) { dst[pos++]=(uint8_t)rank; rank>>=8; }
        }
    }
    return pos;
}

int niron_nice_encode(const uint8_t *src,size_t len,unsigned mask,
                      uint8_t *dst,size_t cap,size_t *written) {
    unsigned mode=0;
    size_t size=0,n=len/2;
    if (!written || (!dst && cap)) return NIRON_NICE_INVALID;
    int status=niron_nice_plan(src,len,mask,&mode,&size);
    if (status) return status;
    if (cap<size) return NIRON_NICE_LIMIT;
    dst[0]=(uint8_t)mode;
    for (unsigned j=0;j<8;++j) dst[1+j]=(uint8_t)((uint64_t)n>>(8*j));
    size_t pos=9;
    if (mode!=5) pos+=put_payload(src,n,mode,dst+pos);
    else for (size_t i=0;i<n;i+=256) {
        unsigned m=0;
        size_t k=min_size(n-i,256);
        (void)choose(k,markers(src+2*i,k),mask,&m);
        dst[pos++]=(uint8_t)m;
        pos+=put_payload(src+2*i,k,m,dst+pos);
    }
    *written=pos;
    return 0;
}

/* A NULL destination validates without writing. Every read is guarded.
   Prefix accumulator never reads past the logical payload. */
static int get_payload(const uint8_t *src,size_t len,size_t n,unsigned mode,
                       uint8_t *dst,size_t *used) {
    size_t pos=0;
    if (mode==0 || mode==1) {
        size_t total=mode==0 ? n : 2*n;
        if (len<total) return 2;
        for (size_t i=0;i<n;++i) {
            unsigned v=src[mode==0 ? i : 2*i];
            unsigned r=mode==0 ? 0 : src[2*i+1];
            if (r>20) return 2;
            if (dst) { dst[2*i]=(uint8_t)v; dst[2*i+1]=(uint8_t)r; }
        }
        pos=total;
    } else if (mode==2) {
        uint32_t acc=0;
        unsigned bits=0;
        for (size_t i=0;i<n;++i) {
            /* A record needs 9 or 14 bits and at most seven are buffered. */
            if (pos==len) return 2;
            acc|=(uint32_t)src[pos++]<<bits;
            bits+=8;
            unsigned w=(acc&1) ? 14u : 9u;
            if (bits<w) {
                if (pos==len) return 2;
                acc|=(uint32_t)src[pos++]<<bits; bits+=8;
            }
            unsigned x=acc&((1u<<w)-1u);
            unsigned r=w==14 ? (x>>1)&31u : 0;
            unsigned v=x>>(w==14 ? 6 : 1);
            if (w==14 && (!r || r>20)) return 2;
            if (dst) { dst[2*i]=(uint8_t)v; dst[2*i+1]=(uint8_t)r; }
            acc>>=w; bits-=w;
        }
        if (acc) return 2;
    } else if (mode==3) {
        for (size_t i=0;i<n;i+=8) {
            size_t k=min_size(n-i,8);
            if (len-pos<1+k) return 2;
            unsigned flags=src[pos++];
            if (flags>>k) return 2;
            const uint8_t *values=src+pos;
            pos+=k;
            for (size_t j=0;j<k;++j) {
                unsigned r=0;
                if ((flags>>j)&1u) {
                    if (pos==len) return 2;
                    r=src[pos++];
                    if (!r || r>20) return 2;
                }
                if (dst) { dst[2*(i+j)]=values[j]; dst[2*(i+j)+1]=(uint8_t)r; }
            }
        }
    } else if (mode==4) {
        for (size_t i=0;i<n;i+=5) {
            size_t k=min_size(n-i,5);
            if (len-pos<8) return 2;
            for (size_t j=k;j<5;++j) if (src[pos+j]) return 2;
            uint32_t rank=(uint32_t)src[pos+5]|((uint32_t)src[pos+6]<<8)|((uint32_t)src[pos+7]<<16);
            for (size_t j=k;j;--j) {
                /* Exact divmod for rank < 2^24, no hardware DIV needed.
                   M=floor(2^32/21); correction by at most one. */
                uint32_t q=(uint32_t)(((uint64_t)rank*204522252u)>>32);
                uint32_t r=rank-q*21u,fix=(uint32_t)(r>=21u);
                q+=fix; r-=fix*21u; rank=q;
                if (dst) { dst[2*(i+j-1)]=src[pos+j-1]; dst[2*(i+j-1)+1]=(uint8_t)r; }
            }
            if (rank) return 2;
            pos+=8;
        }
    } else return 2;
    *used=pos;
    return 0;
}

static int read_frame(const uint8_t *src,size_t len,uint8_t *dst,size_t *count) {
    if (!src || len<9) return 2;
    uint64_t n64=0;
    for (unsigned j=0;j<8;++j) n64|=(uint64_t)src[1+j]<<(8*j);
    if (n64>NIRON_NICE_MAX_RECORDS) return 3;
    size_t n=(size_t)n64,pos=9,used=0;
    unsigned mode=src[0];
    if (mode!=5) {
        if (get_payload(src+pos,len-pos,n,mode,dst,&used)) return 2;
        pos+=used;
    } else {
        if (!n) return 2;
        for (size_t i=0;i<n;i+=256) {
            if (pos==len) return 2;
            unsigned m=src[pos++];
            size_t k=min_size(n-i,256);
            if (get_payload(src+pos,len-pos,k,m,dst ? dst+2*i : 0,&used)) return 2;
            pos+=used;
        }
    }
    if (pos!=len) return 2;
    *count=n;
    return 0;
}

int niron_nice_validate(const uint8_t *src,size_t len,size_t *count) {
    if (!count) return 2;
    return read_frame(src,len,0,count);
}

int niron_nice_decode(const uint8_t *src,size_t len,uint8_t *dst,size_t cap,size_t *written) {
    size_t n=0;
    if (!written || (!dst && cap)) return 2;
    int status=read_frame(src,len,0,&n);
    if (status) return status;
    if (cap<2*n) return 3;
    status=read_frame(src,len,dst,&n);
    if (status) return status;
    *written=2*n;
    return 0;
}
