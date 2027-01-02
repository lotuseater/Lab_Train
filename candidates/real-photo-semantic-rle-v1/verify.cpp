#include <cassert>
#include <iostream>
#include <sstream>
#include <string>
#include <unordered_set>
int main() {
    std::string line;
    unsigned rows=0, positives=0, negatives=0;
    std::unordered_set<std::string> ids;
    while (std::getline(std::cin,line)) {
        std::istringstream in(line); std::string id,status; int n;
        if (!(in>>id>>status) || !ids.insert(id).second) return 1;
        if(status=="outlined") {
            unsigned sum=0,count=0,foreground=0;
            while(in>>n) {
                if(n<0 || (count && n==0) || n>4096) return 2;
                sum+=unsigned(n); if(count%2) foreground+=unsigned(n);
                ++count;
            }
            if(!in.eof() || sum!=4096 || count<2 || !foreground) return 3;
            ++positives;
        } else {
            if(status!="target_absent" && status!="ambiguous_target") return 4;
            std::string extra; if(in>>extra) return 5; ++negatives;
        }
        ++rows;
    }
    if(rows!=456 || positives!=290 || negatives!=166) return 6;
    std::cout<<rows<<" verified, "<<positives<<" nonempty RLE masks, "<<negatives<<" negative/ambiguous labels\n";
}
