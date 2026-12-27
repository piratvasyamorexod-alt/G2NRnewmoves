#pragma once
#include <cmath>
namespace G2NRSprint {
// A short release from a running-start animation is not a request for the
// automatic full-speed successor. The native _Stand call is the trigger.
inline bool CancelR3Start(bool fast,bool released,bool otherMovement,bool safe,
                          bool exactStart,bool fading,float frame,int frames,float fps) {
    return fast&&released&&!otherMovement&&safe&&exactStart&&!fading
        &&frames==47&&std::isfinite(fps)&&std::fabs(fps-50.f)<.01f
        &&std::isfinite(frame)&&frame>=0.f&&frame<float(frames);
}
}
