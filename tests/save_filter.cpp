#include "../src/save_filter.hpp"
#include <cassert>
#include <string>
#include <stdexcept>
struct TestArray {
    std::string* parray=nullptr;
    int numAlloc=0,numInArray=0;
    ~TestArray(){delete[] parray;}
    TestArray()=default;
    TestArray(const TestArray&)=delete;
    TestArray& operator=(const TestArray&)=delete;
    int GetNumInList() const {return numInArray;}
    const std::string& operator[](int i) const{return parray[i];}
    void AllocAbs(int n){
        if(n<=numAlloc)return;
        auto* p=new std::string[n];
        for(int i=0;i<numInArray;++i)p[i]=parray[i];
        delete[] parray;parray=p;numAlloc=n;
    }
    void InsertEnd(const std::string& s){AllocAbs(numInArray+1);parray[numInArray++]=s;}
};
int main(){
    TestArray a;
    a.InsertEnd("native-a");a.InsertEnd("owned");a.InsertEnd("native-b");a.InsertEnd("owned");a.InsertEnd("native-a");
    const auto* old=a.parray;
    auto omit=[](const std::string& s){return s=="owned";};
    {
        G2NRSprint::ScopedArchiveFilter f(a,omit);
        assert(f.removed()==2&&a.GetNumInList()==3);
        assert(a[0]=="native-a"&&a[1]=="native-b"&&a[2]=="native-a");
        assert(a.parray!=old);
        // Temporary storage is isolated; original storage and names survive.
        assert(old[1]=="owned"&&old[3]=="owned");
    }
    assert(a.parray==old&&a.GetNumInList()==5&&a[1]=="owned"&&a[3]=="owned");
    try {G2NRSprint::ScopedArchiveFilter f(a,omit);throw std::runtime_error("archive failed");}
    catch(...){assert(a.parray==old&&a.GetNumInList()==5);}
    TestArray all;all.InsertEnd("owned");
    {G2NRSprint::ScopedArchiveFilter f(all,omit);assert(f.removed()==1&&all.GetNumInList()==0);}
    assert(all.GetNumInList()==1);
    TestArray none;none.InsertEnd("native");
    auto* p=none.parray;
    {G2NRSprint::ScopedArchiveFilter f(none,omit);assert(f.removed()==0&&none.parray==p);}
}
