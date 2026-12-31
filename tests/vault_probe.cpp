#include "../src/VaultProbe.hpp"
#include <cassert>
#include <limits>
using namespace G2NRSprint::vault;
struct Scene {
    float start=165, height=80, depth=32;
    bool cliff=false,ceiling=false,dynamic=false,slanted=false,sideMissing=false,noWall=false,water=false;
    Hit operator()(Point a,Point b)const{
        if(a.y==b.y){
            if(a.y>100) return ceiling?Hit{Kind::Static,{a.x,a.y,start},{0,0,-1}}:Hit{};
            if(noWall||a.z>start||b.z<start||a.y>=height||(sideMissing&&a.x>40))return {};
            return {dynamic?Kind::Other:Kind::Static,{a.x,a.y,start},{0,0,slanted?-.5f:-1.f}};
        }
        if(a.z>=start&&a.z<=start+depth)
            return {Kind::Static,{a.x,height,a.z},{0,1,0}};
        if(a.z>start+depth&&cliff)return {};
        if(a.z>start+depth&&water)return {Kind::Other,{a.x,0,a.z},{0,1,0}};
        return {Kind::Static,{a.x,0,a.z},{0,1,0}};
    }
};
int main(){
    Scene x;auto s=inspect(x);assert(s.result==Result::Candidate&&s.front==165&&s.height==80&&s.depth==35);
    x.noWall=true;assert(inspect(x).result==Result::NoWall);x={};
    x.start=100;assert(inspect(x).result==Result::Front);x={};
    x.dynamic=true;assert(inspect(x).result==Result::Front);x={};
    x.slanted=true;assert(inspect(x).result==Result::Front);x={};
    x.sideMissing=true;assert(inspect(x).result==Result::Front);x={};
    x.height=170;assert(inspect(x).result==Result::Top);x={};
    x.depth=90;assert(inspect(x).result==Result::Depth);x={};
    x.depth=12;assert(inspect(x).result==Result::Top);x={};
    x.cliff=true;assert(inspect(x).result==Result::Depth);x={};
    x.water=true;assert(inspect(x).result==Result::Depth);x={};
    x.ceiling=true;assert(inspect(x).result==Result::Clearance);
    assert(inspect([](Point,Point){return Hit{Kind::Static,{0,0,std::numeric_limits<float>::quiet_NaN()},{0,0,-1}};}).result==Result::Front);
}
