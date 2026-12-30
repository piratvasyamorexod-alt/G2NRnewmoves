#include "../src/NativeFallSlots.hpp"
#include <cassert>
#include <cstdio>
struct Ani {int no;};
struct Table {Ani* data[3]{};int GetNumInList()const{return 3;}Ani*& operator[](int i){return data[i];}};
struct Proto {Table protoAnis;};
int main(){
 Ani native{1},base{2},faith{3},alien{4};Proto original{{{nullptr,&native,nullptr}}},fallback{{{nullptr,&base,nullptr}}},alt{{{nullptr,&faith,nullptr}}};
 G2NRSprint::NativeFallSlot<Proto,Ani> slot;
 auto lookup=[&](){return alt.protoAnis[1]?alt.protoAnis[1]:fallback.protoAnis[1]?fallback.protoAnis[1]:original.protoAnis[1];};
 assert(!slot.bind(&alt,&faith,2));assert(slot.bind(&alt,&faith,1));assert(slot.set(false)&&lookup()==&base);
 assert(slot.set(true)&&lookup()==&faith);assert(slot.set(false)&&lookup()==&base);
 assert(slot.set(true)&&slot.set(true));alt.protoAnis[1]=&alien;assert(!slot.set(false));assert(lookup()==&alien);
 assert(original.protoAnis[1]==&native&&fallback.protoAnis[1]==&base);
 // Two magic/normal alternatives may share one existing ID but never
 // become visible simultaneously, including a re-entrant impact.
 Ani magV6{5},magFaith{6};Proto m1{{{nullptr,&magV6,nullptr}}},m2{{{nullptr,&magFaith,nullptr}}};
 G2NRSprint::NativeFallSlot<Proto,Ani> v6,mf;
 assert(v6.bind(&m1,&magV6,1)&&v6.set(false));
 assert(mf.bind(&m2,&magFaith,1)&&mf.set(false));
 assert(!G2NRSprint::nativeFallSlotConflicts(v6,mf));
 // Regression: a preloaded magic prototype remains in the list even
 // when its sole animated ID falls through to the normal base.
 assert(G2NRSprint::nativeFallSlotHidden(v6,&m1));
 assert(!G2NRSprint::nativeFallSlotHidden(v6,&m2));
 assert(v6.set(true)&&!G2NRSprint::nativeFallSlotHidden(v6,&m1));
 assert(v6.set(false)&&G2NRSprint::nativeFallSlotHidden(v6,&m1));
 m1.protoAnis[1]=&alien;
 assert(!G2NRSprint::nativeFallSlotHidden(v6,&m1));
 m1.protoAnis[1]=nullptr; v6.failed=true;
 assert(!G2NRSprint::nativeFallSlotHidden(v6,&m1));v6.failed=false;
 assert(v6.set(true)&&G2NRSprint::nativeFallSlotConflicts(mf,v6));
 assert(v6.set(false)&&!G2NRSprint::nativeFallSlotConflicts(mf,v6));
 assert(mf.set(true)&&G2NRSprint::nativeFallSlotConflicts(v6,mf));
 assert(mf.set(false)&&!G2NRSprint::nativeFallSlotConflicts(v6,mf));
std::puts("native landing slot: existing ID, hide, arm, restore and foreign-owner refusal checked");
}
