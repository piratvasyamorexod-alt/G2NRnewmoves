#pragma once
#include <cmath>
#include <initializer_list>
namespace G2NRSprint::vault {
// Read-only candidate geometry. Coordinates relative to the native floor;
// x = right, y = up, z = forward. No effect on collision or locomotion.
struct Point {float x=0,y=0,z=0;};
enum class Kind {None,Static,Other};
struct Hit {Kind kind=Kind::None;Point p{},n{};};
enum class Result {NoWall,Front,Top,Depth,Landing,Clearance,Candidate};
struct Sample {Result result=Result::NoWall;float front=0,height=0,depth=0;int rays=0;};
inline bool finite(Point p){return std::isfinite(p.x)&&std::isfinite(p.y)&&std::isfinite(p.z);}
inline bool surface(Hit h){return h.kind==Kind::Static&&finite(h.p)&&finite(h.n);}
inline bool floor(Hit h,float low,float high){return surface(h)&&h.n.y>.90f&&h.p.y>=low&&h.p.y<=high;}
inline const char* name(Result r){
    switch(r){case Result::NoWall:return "no-wall";case Result::Front:return "front";
    case Result::Top:return "top";case Result::Depth:return "depth";case Result::Landing:return "landing";
    case Result::Clearance:return "clearance";case Result::Candidate:return "candidate";}
    return "unknown";
}
template<class Ray> Sample inspect(Ray ray) {
    Sample s;
    auto trace=[&](Point a,Point b){++s.rays;return ray(a,b);};
    auto h=trace({0,40,0},{0,40,205});
    if(h.kind==Kind::None)return s;
    s.result=Result::Front;
    if(!surface(h)||h.n.z>-.94f||std::fabs(h.n.y)>.15f||h.p.z<125||h.p.z>205)return s;
    s.front=h.p.z;
    for(float side:{-45.f,45.f}) {
        auto edge=trace({side,40,s.front-20},{side,40,s.front+12});
        if(!surface(edge)||edge.n.z>-.94f||std::fabs(edge.n.y)>.15f||std::fabs(edge.p.z-s.front)>4)return s;
    }
    s.result=Result::Top;
    auto down=[&](float x,float z){return trace({x,145,z},{x,-55,z});};
    h=down(0,s.front+12);
    if(!floor(h,65,90))return s;
    s.height=h.p.y;
    for(float side:{-45.f,36.f,45.f})for(float z:{8.f,22.f}) {
        h=down(side,s.front+z);
        if(!floor(h,s.height-3,s.height+3))return s;
    }
    s.result=Result::Depth;
    // Find the rear transition in 5cm steps. Wide tables, roofs and
    // normal ledges intentionally fail this early diagnostic.
    for(float z=25;z<=60;z+=5) {
        h=down(0,s.front+z);
        if (floor(h,-5,5)){s.depth=z;break;}
        if(!floor(h,s.height-3,s.height+3))return s;
    }
    if(s.depth<30||s.depth>40)return s;
    s.result=Result::Landing;
    for(float side:{-45.f,0.f,45.f})for(float z:{50.f,105.f,175.f,245.f,315.f}) {
        if(!floor(down(side,s.front+z),-5,5))return s;
    }
    s.result=Result::Clearance;
    // Conservative sample corridor; NOT a swept capsule or proof of safe
    // motion. It must not be used by itself to start the animation.
    for(float side:{-50.f,0.f,50.f})for(float y:{105.f,155.f,205.f}) {
        h=trace({side,y,0},{side,y,s.front+315});
        if(h.kind!=Kind::None)return s;
    }
    s.result=Result::Candidate;return s;
}
}
