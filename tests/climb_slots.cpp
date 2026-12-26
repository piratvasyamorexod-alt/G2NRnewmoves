#include "../src/climb_slots.hpp"
#include <cassert>
int main(){ int native=1,climb=2; int* slot=&climb; using G2NRSprint::SetOwnedSlot; assert(SetOwnedSlot(slot,&climb,false)&&slot==nullptr); assert(SetOwnedSlot(slot,&climb,false)&&slot==nullptr); assert(SetOwnedSlot(slot,&climb,true)&&slot==&climb); slot=&native; assert(!SetOwnedSlot(slot,&climb,false)&&slot==&native); assert(!SetOwnedSlot(slot,&climb,true)&&slot==&native); assert(!SetOwnedSlot(slot,static_cast<int*>(nullptr),true)); 
  // All three independent overlays can own the same native exit ID. Their
  // separately allocated slots cannot modify the base table.
  int high=3,medium=4,low=5; int* highSlot=nullptr; int* midSlot=nullptr; int* lowSlot=nullptr;
  auto resolve=[&](){return lowSlot?lowSlot:midSlot?midSlot:highSlot?highSlot:&native;};
  assert(resolve()==&native);
  assert(SetOwnedSlot(highSlot,&high,true));assert(resolve()==&high);
  assert(SetOwnedSlot(highSlot,&high,false));assert(resolve()==&native);
  assert(SetOwnedSlot(midSlot,&medium,true));assert(resolve()==&medium);
  assert(SetOwnedSlot(midSlot,&medium,false));assert(resolve()==&native);
  assert(SetOwnedSlot(lowSlot,&low,true));assert(resolve()==&low);
  assert(SetOwnedSlot(lowSlot,&low,false));assert(resolve()==&native);
  assert(high==3&&medium==4&&low==5&&native==1);
}
