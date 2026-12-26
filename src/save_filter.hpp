#pragma once
#include <utility>
namespace G2NRSprint {
// A synchronous archive needs a filtered view of the NPC's overlay-name
// list, not a change to the live model. Keep the original backing store
// intact and restore it during scope exit; no animation resources are freed.
template<class Array,class Predicate>
class ScopedArchiveFilter {
    Array& original;
    Array filtered;
    int removedCount=0;
    bool swapped=false;
    void swapStorage() noexcept {
        using std::swap;
        swap(original.parray,filtered.parray);
        swap(original.numAlloc,filtered.numAlloc);
        swap(original.numInArray,filtered.numInArray);
    }
public:
    ScopedArchiveFilter(Array& list,Predicate omit):original(list) {
        const int n=list.GetNumInList();
        if(n<=0) return;
        for(int i=0;i<n;++i) if(omit(list[i])) ++removedCount;
        if(!removedCount) return;
        filtered.AllocAbs(n-removedCount);
        for(int i=0;i<n;++i) if(!omit(list[i])) filtered.InsertEnd(list[i]);
        swapStorage();
        swapped=true;
    }
    ~ScopedArchiveFilter() {if(swapped) swapStorage();}
    ScopedArchiveFilter(const ScopedArchiveFilter&)=delete;
    ScopedArchiveFilter& operator=(const ScopedArchiveFilter&)=delete;
    int removed() const {return removedCount;}
};
template<class Array,class Predicate>
ScopedArchiveFilter(Array&,Predicate)->ScopedArchiveFilter<Array,Predicate>;
}
