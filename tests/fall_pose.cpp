#include "../src/FallPose.hpp"
#include <cassert>
#include <cmath>
#include <initializer_list>
using namespace G2NRSprint::fallpose;
double norm(Vec v){return std::sqrt(v.x*v.x+v.y*v.y+v.z*v.z);}
int main(){
    assert(magicForwardExit(true,false,false));assert(!magicForwardExit(false,false,false));
    assert(!magicForwardExit(true,true,false));assert(!magicForwardExit(true,false,true));
    assert(magicGroundedRepeat(3,true,true,true,2.,4.,-119.,5.));
    assert(!magicGroundedRepeat(2,true,true,true,2.,4.,-119.,5.));
    assert(!magicGroundedRepeat(4,false,true,true,2.,4.,-119.,5.));
    assert(!magicGroundedRepeat(4,true,true,false,2.,4.,-119.,5.));
    assert(!magicGroundedRepeat(4,true,true,true,2.,40.,-119.,5.));
    assert(!magicGroundedRepeat(4,true,true,true,2.,4.,-1200.,500.));
    assert(hardCandidate(350.,900.,100.,2.));
    // Captured 0.4.30 normal (W=1) and stationary (W=0) two metre falls.
    assert(hardCandidate(202.7,621.4,0.,6.3));
    assert(hardCandidate(201.3,623.4,0.,9.2));
    assert(!hardCandidate(202.7,599.9,0.,6.3));
    assert(!hardCandidate(145.6,587.4,150.3,6.8));
    assert(!hardCandidate(350.,900.,350.,2.));
    assert(!hardCandidate(54.,365.,20.,2.));
    assert(!hardCandidate(350.,900.,100.,-20.));
    assert(!hardCandidate(350.,900.,100.,100.));

    assert(jointIndex(0)==-1 && jointIndex(7)==-1 && jointIndex(24)==-1);
    assert(jointIndex(26)>=0);
    for(bool magic:{false,true}){
        for(int j=0;j<18;++j){
            assert(norm(air(magic,0,j))==norm(air(magic,90,j)));
            auto a=air(magic,89.999,j),b=air(magic,0.001,j);
            assert(norm(add(a,scale(b,-1)))<.01);
            assert(norm(landing(magic,0,j))<.001);
            assert(norm(landing(magic,1,j))<.001);
            for(int i=22;i<49;++i)assert(norm(landing(magic,i,j))<.001);
        }
        for(int i=22;i<49;++i)assert(norm(landing(magic,i,-1))<.001);
    }
    for(int j:{16,17,18}){
        int k=jointIndex(j);
        for(int i=0;i<90;++i)assert(norm(air(true,i,k))<.001);
        for(int i=0;i<49;++i)assert(norm(landing(true,i,k))<.001);
    }
    AirClock c;c.start();c.advance(.02,800.,400.,false);assert(c.weight<.2);
    for(int i=0;i<20;++i)c.advance(.02,800.,400.,false);
    assert(c.weight>.95);
    double previous=c.weight;
    c.advance(.02,1.,500.,false);assert(c.weight<previous&&previous-c.weight<=.121);
    for(int i=0;i<10;++i){c.advance(.02,0.,500.,true);}
    assert(c.weight<.001);
    assert(c.phase>=0&&c.phase<90);
    c.advance(.21,0.,100.,false);assert(!c.active);
    Observation o;o.sample(100,0,500,0);o.sample(120,1,490,2);assert(o.valid);
    assert(std::abs(o.up+500.)<.001);assert(std::abs(o.drop()-10.)<.001);
    o.sample(140,2000,2000,2000);assert(o.drop()==0.);
    FloorSignal floor;floor.sample(0.,-12.);floor.sample(0.,-12.);assert(!floor.valid);
    floor.sample(100.,-12.);assert(!floor.valid);floor.sample(88.,-12.);assert(floor.valid);
    floor.sample(87.9,-12.);assert(!floor.valid);
    assert(!chooseFaith2(42,500,false));
    assert(!chooseFaith2(42,-1,true));
    int low=0,high=0;for(unsigned i=1;i<2000;++i){low+=chooseFaith2(i,100.,true);high+=chooseFaith2(i,800.,true);}
    assert(low>400&&high>low&&high<1700);
}
