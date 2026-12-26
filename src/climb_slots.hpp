#pragma once
namespace G2NRSprint {
template<class T> bool SetOwnedSlot(T*& slot,T* owned,bool visible) {
    if (!owned || (slot && slot!=owned)) return false;
    slot=visible?owned:nullptr;return true;
}
}
