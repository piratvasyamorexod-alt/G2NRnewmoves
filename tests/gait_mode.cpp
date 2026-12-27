#include "../src/gait_mode.hpp"
#include <cassert>
int main() {
 using G2NRSprint::Gait;using G2NRSprint::DesiredGait;
 assert(DesiredGait(false,false,false,false)==Gait::Native);
 assert(DesiredGait(true,false,false,false)==Gait::R1);
 assert(DesiredGait(false,true,false,false)==Gait::R3);
 assert(DesiredGait(true,true,false,false)==Gait::R3);
 assert(DesiredGait(true,true,true,false)==Gait::Native);
 assert(DesiredGait(true,false,false,true)==Gait::Native);
 assert(DesiredGait(false,true,false,true)==Gait::Native);
 assert(DesiredGait(true,false,true,false)==Gait::R1);
 assert(!G2NRSprint::CanSwitch(true,true,true));
 assert(!G2NRSprint::CanSwitch(true,false,false));
 assert(G2NRSprint::CanSwitch(false,false,true));
 assert(G2NRSprint::CanSwitch(true,true,false));
}
