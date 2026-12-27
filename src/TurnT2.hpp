// Engine-neutral additive pose sampler. C++11 or later, no external dependencies.
// Input MUST be a fresh local HUMANS R1 pose, row-major [34][4][4], cm,
// column vector convention. One State per actor. No root / movement writes.
#pragma once
#include "TurnT2Data.hpp"
#include "TurnR3Data.hpp"
#include <cmath>
namespace turnt2 {
inline double clamp(double a,double lo,double hi){ return a<lo?lo:a>hi?hi:a; }
struct Channels { double leg,body,look; };
struct State {
    // Piecewise-constant measured rate, integrated across nine 20 ms bins.
    struct Segment {double value,seconds;};
    Segment samples[192]{};
    unsigned newest=0,count=0;
    bool valid=false;
    double last=0;
    void reset(){count=0;valid=false;}
    Channels measure(double yawDegrees,double dtSeconds,bool active=true){
        if(!active || !std::isfinite(yawDegrees)){reset();return {};}
        if(!valid || !std::isfinite(dtSeconds) || dtSeconds<=0 || dtSeconds>.2){
            count=0;valid=true;last=yawDegrees;return {};
        }
        double dy=std::remainder(yawDegrees-last,360.0);last=yawDegrees;
        return pushRate(dy/dtSeconds,dtSeconds);
    }
    // Alternative for an engine that already measures signed degrees/second.
    // Use this OR measure(), never both in the same frame.
    Channels pushRate(double speed,double dt){
        if(!std::isfinite(speed)||!std::isfinite(dt)||dt<=0||dt>.2){reset();return {};}
        const double a=clamp((std::abs(speed)-2.)/6.,0.,1.);
        newest=(newest+1)%192;
        samples[newest]={clamp(speed,-145.,145.)*a*a*(3.-2.*a),dt};
        if(count<192)++count;
        double out[3]={}; unsigned bin=0; double room=.020;
        for(unsigned j=0;j<count && bin<9;++j){
            const auto &s=samples[(newest+192-j)%192];
            double d=s.seconds;
            while(d>1e-12 && bin<9){
                const double amount=d<room?d:room;
                for(int c=0;c<3;c++)out[c]+=amount*50.*s.value*data::kernel[c*9+bin];
                d-=amount; room-=amount;
                if(room<1e-12){room=.020;++bin;}
            }
        }
        return {out[0],out[1],out[2]};
    }
};
struct Vec { double x,y,z; };
inline Vec operator+(Vec a,Vec b){return {a.x+b.x,a.y+b.y,a.z+b.z};}
inline Vec operator-(Vec a,Vec b){return {a.x-b.x,a.y-b.y,a.z-b.z};}
inline Vec operator*(Vec v,double s){return {v.x*s,v.y*s,v.z*s};}
struct Sample {
    int row,key; double u,t; bool r3;
    Sample(double v,double phase,bool fast=false):r3(fast) {
        v=clamp(v,-145,145);row=0;
        while(row<5 && v>data::rates[row+1])++row;
        u=(v-data::rates[row])/(data::rates[row+1]-data::rates[row]);
        const double period=r3?56.:32.;
        phase=std::fmod(phase,period);if(phase<0)phase+=period;
        if(phase>=period)phase=0;
        key=int(phase);t=phase-key;
    }
    Vec point(int r,int f,int j)const{
        const float* p=(r3?fastdata::pose:data::pose)+((r*(r3?57:33)+f)*20+j)*3;
        return {p[0],p[1],p[2]};
    }
    Vec get(int j)const{
        return (point(row,key,j)*(1-t)+point(row,key+1,j)*t)*(1-u)
              +(point(row+1,key,j)*(1-t)+point(row+1,key+1,j)*t)*u;
    }
};
inline Vec cross(Vec a,Vec b){return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
template<class T> void rotate(T (&m)[4][4],Vec v){
    double a=std::sqrt(v.x*v.x+v.y*v.y+v.z*v.z);
    if(a<1e-12)return;
    const double s=std::sin(a)/a,c=(1-std::cos(a))/(a*a);
    for(int k=0;k<3;++k){
        Vec p={m[0][k],m[1][k],m[2][k]},d=cross(v,p);
        p=p+d*s+cross(v,d)*c;
        m[0][k]=T(p.x);m[1][k]=T(p.y);m[2][k]=T(p.z);
    }
}
// Phase in animation keys [0,32). Pass normalized cycle time * 32, no restart.
// Apply once after sampling R1, before hierarchy evaluation or terrain IK.
template<class T> void apply(T (&local)[34][4][4],double phase,Channels in,double layerWeight=1.,bool fast=false){
    if(!std::isfinite(phase)||!std::isfinite(layerWeight)||!std::isfinite(in.leg)||
       !std::isfinite(in.body)||!std::isfinite(in.look))return;
    if(layerWeight<=0 || (in.leg==0 && in.body==0 && in.look==0))return;
    const double w=clamp(layerWeight,0,1);
    Sample b[3]={{in.leg,phase,fast},{in.body,phase,fast},{in.look,phase,fast}};
    Vec p=b[0].get(0);
    p.y+=.00175*std::abs(clamp(in.look,-145,145)-clamp(in.body,-145,145));
    local[1][0][3]+=T(p.x*w);local[1][1][3]+=T(p.y*w);local[1][2][3]+=T(p.z*w);
    for(int j=0;j<18;++j){
        int bone=data::joint[j];Vec v=b[data::channel[j]].get(j+2);
        if(bone==6)v=v+b[2].get(1)-b[1].get(1);
        rotate(local[bone],v*w);
    }
}
}
