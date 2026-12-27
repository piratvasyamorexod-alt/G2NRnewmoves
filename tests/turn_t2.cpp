#include "../src/TurnT2.hpp"
#include "../src/turn_guard.hpp"
#include <cassert>
#include <cstring>
#include <cmath>
int main() {
    turnt2::State t;
    assert(t.measure(179.,.02).leg==0.);
    auto c=t.measure(-179.,.02);
    assert(c.leg>0.&&c.leg<=100.);
    for(int i=0;i<20;++i)c=t.pushRate(75.,.02);
    assert(std::abs(c.leg-75.)<.001&&std::abs(c.body-75.)<.001);
    for(int i=0;i<20;++i)c=t.pushRate(0.,.02);
    assert(c.leg==0.&&c.body==0.&&c.look==0.);
    double m[34][4][4]{};
    for(int i=0;i<34;++i) for(int j=0;j<4;++j)m[i][j][j]=1.;
    double before[34][4][4];std::memcpy(before,m,sizeof(m));
    turnt2::apply(m,11.3,{0.,0.,0.});
    assert(std::memcmp(m,before,sizeof(m))==0);
    turnt2::apply(m,11.3,{75.,75.,75.});
    assert(std::memcmp(m[0],before[0],sizeof(m[0]))==0);
    assert(std::memcmp(m,before,sizeof(m))!=0);
    assert(m[1][3][3]==1.);
    assert(G2NRSprint::TurnSpeedWeight(520.)==1.);
    assert(G2NRSprint::TurnSpeedWeight(694.444,true)==1.);
    assert(turnt2::Sample(75.,56.,true).key==0);
    assert(turnt2::Sample(75.,55.99,true).key==55);
    assert(turnt2::Sample(75.,32.).key==0);
    assert(turnt2::Sample(75.,31.99).key==31);
    std::memcpy(m,before,sizeof(m));
    turnt2::apply(m,25.5,{75.,75.,75.},1.,true);
    assert(std::memcmp(m[0],before[0],sizeof(m[0]))==0);
    assert(std::memcmp(m,before,sizeof(m))!=0);
    assert(G2NRSprint::TurnSpeedWeight(10.)==0.);
    assert(G2NRSprint::TurnSpeedWeight(1000.)==0.);
    assert(G2NRSprint::TurnDiscontinuous(.02,200.));
    assert(!G2NRSprint::TurnDiscontinuous(.02,10.4));
}
