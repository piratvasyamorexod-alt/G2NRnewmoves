#pragma once
#include <cstddef>
namespace G2NRSprint {
// No global ID insertion. A variant owns one pre-existing ID in a pinned
// sparse overlay. Null entries fall through the native model prototype stack.
template<class Proto,class Ani> struct NativeFallSlot {
    Proto* proto=nullptr; Ani* ani=nullptr; int id=-1;
    bool armed=false,failed=false;
    bool set(bool visible) {
        if(!proto||!ani||id<0||id>=proto->protoAnis.GetNumInList())return false;
        auto& slot=proto->protoAnis[id];
        if(slot&&slot!=ani)return false;
        slot=visible?ani:nullptr; armed=visible; return true;
    }
    bool bind(Proto* p,Ani* a,int i) {
        if(!p||!a||i<0||i>=p->protoAnis.GetNumInList()||p->protoAnis[i]!=a||
           (proto&&proto!=p)||(ani&&ani!=a))return false;
        proto=p;ani=a;id=i;armed=true;return true;
    }
};
// A resident prototype is not a competing overlay if its sole owned entry
// is demonstrably hidden. Fail closed on stale, foreign or armed slots.
template<class Proto,class Ani>
bool nativeFallSlotHidden(const NativeFallSlot<Proto,Ani>& slot,const Proto* proto){
    return proto&&slot.proto==proto&&slot.ani&&!slot.failed&&!slot.armed&&
           slot.id>=0&&slot.id<slot.proto->protoAnis.GetNumInList()&&
           slot.proto->protoAnis[slot.id]==nullptr;
}
template<class Proto,class Ani>
bool nativeFallSlotConflicts(const NativeFallSlot<Proto,Ani>& requested,const NativeFallSlot<Proto,Ani>& other){
    return &requested!=&other&&requested.id>=0&&requested.id==other.id&&other.armed;
}
}
