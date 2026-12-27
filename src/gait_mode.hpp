#pragma once
namespace G2NRSprint {
enum class Gait { Native, R1, R3 };
inline Gait DesiredGait(bool y,bool nativePotion,bool potionFailed,bool foreignConflict) {
    if (foreignConflict) return Gait::Native;
    if (nativePotion) return potionFailed?Gait::Native:Gait::R3;
    return y?Gait::R1:Gait::Native;
}
inline bool CanSwitch(bool oldOwned,bool grounded,bool busy) {
    return !oldOwned || (grounded&&!busy);
}
}
