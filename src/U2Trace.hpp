#pragma once
#include <cmath>
#include <cstdint>
namespace G2NRSprint::u2diag {
struct Motion {
    bool valid=false;
    double vx=0.,vz=0.,dt=0.;
};
// Millisecond game clock wraps naturally as an unsigned 32-bit value.
// A duplicate, teleport, long pause or implausible velocity is invalid, not
// an impression of a reversal. Unit conversion: cm / ms -> m/s (x10).
struct History {
    bool seen=false;std::uint32_t time=0;double x=0.,z=0.;
    void reset(){*this=History{};}
    Motion sample(std::uint32_t now,double px,double pz) {
        if (!std::isfinite(px)||!std::isfinite(pz)) {reset();return {};}
        if (!seen) {seen=true;time=now;x=px;z=pz;return {};}
        const auto millis=now-time;
        if (millis==0) return {};
        const auto dx=px-x,dz=pz-z;time=now;x=px;z=pz;
        if (millis>120||std::hypot(dx,dz)>150.) return {};
        const double vx=dx*10./millis,vz=dz*10./millis;
        if (!std::isfinite(vx)||!std::isfinite(vz)||std::hypot(vx,vz)>10.) return {};
        return {true,vx,vz,double(millis)*.001};
    }
};
inline double angle(double x,double z) {
    return std::atan2(x,z)*180./3.14159265358979323846;
}
inline double wrap(double a) {
    if (!std::isfinite(a)) return 0.;
    a=std::fmod(a+180.,360.);if(a<0.)a+=360.;return a-180.;
}
inline bool fresh(std::uint32_t now,std::uint32_t then,bool observed,std::uint32_t limit=50) {
    return observed&&(now-then)<=limit;
}
inline double difference(const Motion& m,double ix,double iz) {
    if(!m.valid||std::hypot(m.vx,m.vz)<.1||std::hypot(ix,iz)<.1) return -1.;
    return std::abs(wrap(angle(ix,iz)-angle(m.vx,m.vz)));
}
}
