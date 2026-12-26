#include "../src/climb_slots.hpp"
#include <cassert>
int main(){ int native=1,climb=2; int* slot=&climb; using G2NRSprint::SetOwnedSlot; assert(SetOwnedSlot(slot,&climb,false)&&slot==nullptr); assert(SetOwnedSlot(slot,&climb,false)&&slot==nullptr); assert(SetOwnedSlot(slot,&climb,true)&&slot==&climb); slot=&native; assert(!SetOwnedSlot(slot,&climb,false)&&slot==&native); assert(!SetOwnedSlot(slot,&climb,true)&&slot==&native); assert(!SetOwnedSlot(slot,static_cast<int*>(nullptr),true)); }
