#pragma once
#include "FallPoseData.hpp"
#include <cmath>
#include <cstdint>
namespace G2NRSprint::fallpose {
inline double clamp(double x,double lo,double hi){return x<lo?lo:x>hi?hi:x;}
inline double ease(double u){u=clamp(u,0.0,1.0);return u*u*u*(10.+u*(-15.+6.*u));}
struct Vec {double x=0.,y=0.,z=0.;};
inline Vec add(Vec a, Vec b){return {a.x+b.x,a.y+b.y,a.z+b.z};}
inline Vec scale(Vec a,double k){return {a.x*k,a.y*k,a.z*k};}
inline Vec interpolate(Vec a,Vec b,double f){return add(scale(a,1.-f),scale(b,f));}
inline int jointIndex(int bone){
    for(int i=0;i<18;++i)if(fall_data::joints[i]==bone)return i;
    return -1;
}
inline Vec load(const float* p){return {p[0],p[1],p[2]};}
// This is an additive local-pose layer only. Absolute root and all sockets
// remain the engine's responsibility. The two tables are the approved Air3
// (periodic) and Faith2 (finite; first 2 and last 27 keys unchanged).
inline Vec air(bool magic,double phase,int j) {
    if(j<0||j>=18||!std::isfinite(phase))return {};
    phase=std::fmod(phase,90.);if(phase<0)phase+=90.;
    int k=int(phase);double f=phase-k;
    auto offset=[&](int n){return ((int(magic)*91+n)*18+j)*3;};
    return interpolate(load(fall_data::air+offset(k)),load(fall_data::air+offset(k+1)),f);
}
inline Vec landing(bool magic,double phase,int j) {
    // j=-1 selects pelvis translation and otherwise joint slot 0..17.
    if(j<-1||j>=18||!std::isfinite(phase))return {};
    if(phase>=22.)return {};
    phase=clamp(phase,0.,22.)*fall_data::land_substeps;
    int k=int(phase);int hi=k<fall_data::land_frames-1?k+1:k;double f=phase-k;
    auto offset=[&](int n){return ((int(magic)*fall_data::land_frames+n)*19+j+1)*3;};
    return interpolate(load(fall_data::land+offset(k)),load(fall_data::land+offset(hi)),f);
}
inline double approach(double a,double b,double maxStep){return a+clamp(b-a,-maxStep,maxStep);}
struct AirClock {
    double phase=0., elapsed=0., weight=0.;
    bool active=false;
    void reset(){*this=AirClock{};}
    void start(){reset();active=true;}
    void advance(double dt,double aboveFloorCm,double downCmS,bool fading){
        if(!active)return;
        if(!std::isfinite(dt)||dt<0.||dt>.20){reset();return;}
        elapsed+=dt;phase=std::fmod(phase+50.*dt,90.);
        double wanted=ease(elapsed/.20);
        // Only a conservative visual preparation. Above-floor and vertical
        // motion are observations; no physical velocity or collision altered.
        if(std::isfinite(aboveFloorCm)&&std::isfinite(downCmS)&&
           aboveFloorCm>=-20.&&aboveFloorCm<1000.&&downCmS>100.&&downCmS<3000.) {
            const double dist=clamp(aboveFloorCm-10.,0.,1000.);
            // Stable positive solution of d=v*t + 1/2*g*t², centimetres.
            const double t=2.*dist/(downCmS+std::sqrt(downCmS*downCmS+1962.*dist));
            wanted*=ease(t/.22);
        }
        if(fading)wanted=0.;
        // Bound each visual weight change even if the estimated floor
        // suddenly changes (ledge, terrain switch). Native channel weight
        // also fades the visual offset when an actual landing begins.
        weight=approach(weight,wanted,dt*6.0);
    }
};
struct Observation {
    bool valid=false;
    std::uint32_t ms=0;
    double x=0.,y=0.,z=0.,up=0.,horizontal=0.,startY=0.,highestY=0.;
    void reset(){*this=Observation{};}
    void sample(std::uint32_t now,double px,double py,double pz) {
        if(!(std::isfinite(px)&&std::isfinite(py)&&std::isfinite(pz))){reset();return;}
        if(!valid){valid=true;ms=now;x=px;y=py;z=pz;startY=highestY=py;return;}
        const std::uint32_t diff=now-ms;
        if(diff==0)return;
        const double dt=diff*.001;
        if(dt>.2 || std::hypot(px-x,pz-z)>200. || std::abs(py-y)>200.) {
            reset();sample(now,px,py,pz);return;
        }
        up=(py-y)/dt;horizontal=std::hypot(px-x,pz-z)/dt;
        if(py>highestY)highestY=py;
        ms=now;x=px;y=py;z=pz;
    }
    double drop()const{return valid?std::fmax(0.,highestY-y):0.;}
};
// A stale aboveFloor=0 should not suppress the air pose for an entire
// long fall. Trust a preparation distance only after two observations
// actually move down together with the hero.
struct FloorSignal {
    bool seen=false,valid=false;
    double previous=0.;
    void reset(){*this=FloorSignal{};}
    void sample(double floor,double dy) {
        if(!std::isfinite(floor)||floor< -20.||floor>1000.||!std::isfinite(dy)){reset();return;}
        valid=seen&&dy<-.10&&floor<previous-.01&&
              std::abs((floor-previous)-dy)<std::fmax(5.,std::abs(dy)*.6);
        previous=floor;seen=true;
    }
};
// Conservative hard impacts: native landing event still decides damage.
// This authored low-start starts nearly stationary, so do not select it
// on a moving V6 landing or on an invalid terrain measurement.
// A grounded native stand transition is already active. Only remove the
// obsolete airborne animation on repeated impact; never alter physics,
 // start a landing artificially, or touch a different animation.
inline bool magicGroundedRepeat(unsigned callbacks,bool nativeStandActive,bool fallHoldActive,bool staticFloor,
                                double floorGap,double feetGap,double up,double horizontal){
    return callbacks>=3&&nativeStandActive&&fallHoldActive&&staticFloor&&
        std::isfinite(floorGap)&&std::isfinite(feetGap)&&std::isfinite(up)&&std::isfinite(horizontal)&&
        floorGap>=-8.&&floorGap<=10.&&std::abs(feetGap)<=12.&&std::abs(up)<=220.&&
        horizontal>=0.&&horizontal<=120.;
}
inline bool magicForwardExit(bool w,bool back,bool strafe){return w&&!back&&!strafe;}
inline bool hardCandidate(double drop,double down,double horizontal,double floor){
    return std::isfinite(drop)&&std::isfinite(down)&&std::isfinite(horizontal)&&std::isfinite(floor)&&
           drop>=180.&&drop<=650.&&down>=600.&&down<=1400.&&horizontal>=0.&&horizontal<=120.&&floor>=-8.&&floor<=12.;
}
// Per-fall decision, never global RNG or frame-by-frame random. Weight
// slightly toward Faith2 for higher observed vertical speed. Unknown
// observation conservatively uses the original V6.
inline bool chooseFaith2(std::uint32_t seed,double downwardCmS,bool valid){
    if(!valid||!std::isfinite(downwardCmS)||downwardCmS<0.||downwardCmS>3000.)return false;
    std::uint32_t r=seed?seed:0x9E3779B9u;
    r^=r<<13;r^=r>>17;r^=r<<5;
    const unsigned chance=downwardCmS>=500.?65u:35u;
    return r%100u<chance;
}
}
