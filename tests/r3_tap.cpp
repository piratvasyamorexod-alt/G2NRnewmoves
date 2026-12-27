#include "../src/r3_tap.hpp"
#include <cassert>
#include <limits>
int main() {
 using G2NRSprint::CancelR3Start;
 assert(CancelR3Start(true,true,false,true,true,false,1.f,47,50.f));
 assert(CancelR3Start(true,true,false,true,true,false,45.9f,47,50.f));
 assert(!CancelR3Start(false,true,false,true,true,false,1.f,47,50.f));
 assert(!CancelR3Start(true,false,false,true,true,false,1.f,47,50.f));
 assert(!CancelR3Start(true,true,true,true,true,false,1.f,47,50.f));
 assert(!CancelR3Start(true,true,false,false,true,false,1.f,47,50.f));
 assert(!CancelR3Start(true,true,false,true,false,false,1.f,47,50.f));
 assert(!CancelR3Start(true,true,false,true,true,true,1.f,47,50.f));
 assert(!CancelR3Start(true,true,false,true,true,false,1.f,17,50.f));
 assert(!CancelR3Start(true,true,false,true,true,false,48.f,47,50.f));
 assert(!CancelR3Start(true,true,false,true,true,false,std::numeric_limits<float>::quiet_NaN(),47,50.f));
}
