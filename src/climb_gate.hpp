#pragma once
#include <cmath>
#include <algorithm>
namespace G2NRSprint {
struct ClimbExitGate {
    bool allowed=false;
    float previousFrame=-1.f;
    void reset(){allowed=false;previousFrame=-1.f;}
    bool update(float frame,float terminal,float step,bool can,bool ledge,bool space){
        if (!can || !std::isfinite(frame) || !std::isfinite(terminal) || terminal<1.f || frame<previousFrame){reset();return false;}
        previousFrame=frame;
        if(frame<terminal-8.f){allowed=false;return false;}
        if(ledge){allowed=space;return allowed;}
        // The native ledge correction frees the ledge record just before
        // finishing the clip. Permit only the already verified approach,
        // never a new exit, and only in the final update window.
        const float window=std::isfinite(step)?std::clamp(step,0.f,3.f):0.f;
        if(frame+window+0.25f<terminal || frame>terminal+3.f)allowed=false;
        return allowed;
    }
};
}
