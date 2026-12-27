#include "../src/U2Trace.hpp"
#include <cassert>
#include <limits>
using namespace G2NRSprint::u2diag;
int main(){
    History h;assert(!h.sample(100,0,0).valid);
    auto m=h.sample(120,0,10.4);assert(m.valid&&std::abs(m.vz-5.2)<1e-10);
    assert(std::abs(difference(m,0,-1)-180)<1e-10);
    assert(difference(m,0,0)==-1.);
    assert(!h.sample(120,0,10.4).valid);
    assert(!h.sample(400,0,20).valid);
    assert(h.sample(420,0,30.4).valid);
    assert(!h.sample(440,1000,30.4).valid);
    assert(!h.sample(460,std::numeric_limits<double>::quiet_NaN(),0).valid);
    assert(!h.sample(480,0,0).valid);
    h.reset();assert(!h.sample(0xfffffffeu,0,0).valid);
    auto w=h.sample(18,10,0);assert(w.valid&&std::abs(w.vx-5.)<1e-10);
    assert(fresh(18,0xfffffffeu,true));assert(!fresh(100,0xfffffffeu,true));
    assert(!fresh(5,2,false));assert(wrap(181)==-179);assert(wrap(-181)==179);
    assert(std::abs(difference(w,1,0))<1e-10);
}
