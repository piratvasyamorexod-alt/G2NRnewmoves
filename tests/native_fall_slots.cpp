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
 assert(original.protoAnis[1]==&native&&fallback.protoAnis[1]==&base);std::puts("native landing slot: existing ID, hide, arm, restore and foreign-owner refusal checked");
}
