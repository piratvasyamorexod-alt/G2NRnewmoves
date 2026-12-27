#pragma once
#include <cmath>
namespace G2NRSprint {
// Real observed speed rather than camera, yaw input or intended root velocity.
// Very slow movement into an obstruction and motion far from R3 cadence do
// not receive T2 contact correction. Continuous boundaries in cm/s.
inline double TurnSpeedWeight(double speed) {
    if (!std::isfinite(speed) || speed<=200. || speed>=950.) return 0.;
    const double s=speed<450.?(speed-200.)/250.:speed>750.?(950.-speed)/200.:1.;
    return s*s*(3.-2.*s);
}
inline bool TurnDiscontinuous(double dt,double dist) {
    return !std::isfinite(dt)||dt<=0.||dt>.2||!std::isfinite(dist)||dist<0.||dist>150.||dist/dt>1000.;
}
}
