#include "../src/climb_gate.hpp"
#include <cassert>
int main(){using G2NRSprint::ClimbExitGate;ClimbExitGate g;
for(float f : {61.75f,61.85f,61.90f}) {g.reset();assert(g.update(53.35f,61.f,.4f,true,true,true));assert(g.update(f,61.f,.4f,true,false,false));}
g.reset();assert(!g.update(61.9f,61.f,.4f,true,false,false));
g.reset();assert(g.update(53.35f,61.f,.4f,true,true,true));assert(!g.update(58.f,61.f,.4f,true,false,false));assert(!g.update(61.9f,61.f,.4f,true,false,false));
g.reset();assert(g.update(53.35f,61.f,.4f,true,true,true));assert(!g.update(61.9f,61.f,.4f,false,false,false));assert(!g.update(61.95f,61.f,.4f,true,false,false));
g.reset();assert(g.update(53.35f,61.f,.4f,true,true,true));assert(!g.update(60.5f,61.f,.4f,true,true,false));assert(!g.update(61.9f,61.f,.4f,true,false,false));
g.reset();assert(g.update(53.35f,61.f,.4f,true,true,true));assert(g.update(60.7f,61.f,.5f,true,false,false));assert(!g.update(65.f,61.f,.4f,true,false,false));
g.reset();assert(g.update(53.35f,61.f,.4f,true,true,true));assert(!g.update(1.f,61.f,.4f,true,false,false));
// Short 17-frame low pull at 50 Hz: authorize only while ledge/space are real,
// retain permission across terminal native clear, reject early clear/release.
g.reset();assert(!g.update(7.5f,16.f,.5f,true,true,false));assert(g.update(10.2f,16.f,.5f,true,true,true));assert(g.update(15.7f,16.f,.5f,true,false,false));
g.reset();assert(g.update(10.f,16.f,.5f,true,true,true));assert(!g.update(12.f,16.f,.5f,true,false,false));assert(!g.update(16.f,16.f,.5f,true,false,false));
g.reset();assert(g.update(10.f,16.f,.5f,true,true,true));assert(!g.update(15.8f,16.f,.5f,false,false,false));
g.reset();assert(g.update(10.f,16.f,.5f,true,true,true));assert(!g.update(15.f,16.f,.5f,true,true,false));assert(!g.update(15.8f,16.f,.5f,true,false,false));
}
