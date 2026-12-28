#include "stridemap.h"
#include <algorithm>
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <random>
#include <vector>
using namespace tesseract;
class NetworkIO {
 public:
  StrideMap stride_map_;
  int features=1, item_size=4;
  std::vector<unsigned char> data;
  int NumFeatures() const { return features; }
  bool int_mode() const { return item_size==1; }
  void ResizeToMap(bool mode,const StrideMap& map,int n) {
    stride_map_=map; features=n;item_size=mode?1:4;data.assign((size_t)map.Width()*n*item_size,0);
  }
  void Resize(const NetworkIO& src,int n){ResizeToMap(src.int_mode(),src.stride_map_,n);}
  void CopyTimeStepFrom(int d,const NetworkIO& src,int s);
  void CopyWithXReversal(const NetworkIO&);
  void CopyWithXYTranspose(const NetworkIO&);
  void OldCopyWithXReversal(const NetworkIO&);
  void OldCopyWithXYTranspose(const NetworkIO&);
};
__attribute__((noinline)) void NetworkIO::CopyTimeStepFrom(int d,const NetworkIO& src,int s){
  auto n=features*item_size;std::memcpy(data.data()+size_t(d)*n,src.data.data()+size_t(s)*n,n);
}
void NetworkIO::OldCopyWithXReversal(const NetworkIO &src) {
  int num_features = src.NumFeatures();
  Resize(src, num_features);
  StrideMap::Index b_index(src.stride_map_);
  do {
    StrideMap::Index y_index(b_index);
    do {
      StrideMap::Index fwd_index(y_index);
      StrideMap::Index rev_index(y_index);
      rev_index.AddOffset(rev_index.MaxIndexOfDim(FD_WIDTH), FD_WIDTH);
      do {
        CopyTimeStepFrom(rev_index.t(), src, fwd_index.t());
      } while (fwd_index.AddOffset(1, FD_WIDTH) && rev_index.AddOffset(-1, FD_WIDTH));
    } while (y_index.AddOffset(1, FD_HEIGHT));
  } while (b_index.AddOffset(1, FD_BATCH));
}
void NetworkIO::CopyWithXReversal(const NetworkIO &src) {
  int num_features = src.NumFeatures();
  Resize(src, num_features);
  StrideMap::Index b_index(src.stride_map_);
  do {
    StrideMap::Index y_index(b_index);
    do {
      // Width is the contiguous dimension; no index validation is needed
      // for each timestep within this already validated row.
      const int width = y_index.MaxIndexOfDim(FD_WIDTH) + 1;
      int fwd_t = y_index.t();
      int rev_t = fwd_t + width - 1;
      for (int x = 0; x < width; ++x) {
        CopyTimeStepFrom(rev_t--, src, fwd_t++);
      }
    } while (y_index.AddOffset(1, FD_HEIGHT));
  } while (b_index.AddOffset(1, FD_BATCH));
}
void NetworkIO::OldCopyWithXYTranspose(const NetworkIO &src) {
  int num_features = src.NumFeatures();
  stride_map_ = src.stride_map_;
  stride_map_.TransposeXY();
  ResizeToMap(src.int_mode(), stride_map_, num_features);
  StrideMap::Index src_b_index(src.stride_map_);
  StrideMap::Index dest_b_index(stride_map_);
  do {
    StrideMap::Index src_y_index(src_b_index);
    StrideMap::Index dest_x_index(dest_b_index);
    do {
      StrideMap::Index src_x_index(src_y_index);
      StrideMap::Index dest_y_index(dest_x_index);
      do {
        CopyTimeStepFrom(dest_y_index.t(), src, src_x_index.t());
      } while (src_x_index.AddOffset(1, FD_WIDTH) && dest_y_index.AddOffset(1, FD_HEIGHT));
    } while (src_y_index.AddOffset(1, FD_HEIGHT) && dest_x_index.AddOffset(1, FD_WIDTH));
  } while (src_b_index.AddOffset(1, FD_BATCH) && dest_b_index.AddOffset(1, FD_BATCH));
}
void NetworkIO::CopyWithXYTranspose(const NetworkIO &src) {
  int num_features = src.NumFeatures();
  stride_map_ = src.stride_map_;
  stride_map_.TransposeXY();
  ResizeToMap(src.int_mode(), stride_map_, num_features);
  StrideMap::Index src_b_index(src.stride_map_);
  StrideMap::Index dest_b_index(stride_map_);
  do {
    StrideMap::Index src_y_index(src_b_index);
    StrideMap::Index dest_x_index(dest_b_index);
    do {
      // The source row is contiguous; the transposed destination advances
      // by its full packed row width, including any batch padding.
      const int width = src_y_index.MaxIndexOfDim(FD_WIDTH) + 1;
      const int dest_stride = stride_map_.Size(FD_WIDTH);
      int src_t = src_y_index.t();
      int dest_t = dest_x_index.t();
      for (int x = 0; x < width; ++x) {
        CopyTimeStepFrom(dest_t, src, src_t++);
        dest_t += dest_stride;
      }
    } while (src_y_index.AddOffset(1, FD_HEIGHT) && dest_x_index.AddOffset(1, FD_WIDTH));
  } while (src_b_index.AddOffset(1, FD_BATCH) && dest_b_index.AddOffset(1, FD_BATCH));
}
int main(){
  std::mt19937 rng(76);
  unsigned tests=0; 
  for(int n:{1,3,9,16,48,96})for(bool im:{false,true})for(int k=0;k<100;k++){
    std::vector<std::pair<int,int>> dims;
    for(int b=0,bn=1+rng()%5;b<bn;b++)dims.push_back({1+rng()%48,1+rng()%160});
    StrideMap map;map.SetStride(dims);NetworkIO s,o,p;s.ResizeToMap(im,map,n);
    for(auto& v:s.data)v=rng();
    o.OldCopyWithXReversal(s);p.CopyWithXReversal(s);if(o.data!=p.data)std::abort();tests++;
    o.OldCopyWithXYTranspose(s);p.CopyWithXYTranspose(s);if(o.data!=p.data)std::abort();tests++;
  }
  std::printf("Exact output comparisons: %u\n",tests);
  using F=void(NetworkIO::*)(const NetworkIO&);
  for(auto shape:{std::pair<int,int>{36,350},{12,700},{48,900}})for(int n:{1,16,48})for(bool im:{false,true}){
    StrideMap map;map.SetStride({shape});NetworkIO s,o;s.ResizeToMap(im,map,n);for(auto& v:s.data)v=rng();
    auto time=[&](F method){auto st=std::chrono::steady_clock::now();for(int j=0;j<120;j++)(o.*method)(s);return std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-st).count();};
    for(int k=0;k<2;k++){
      F old=k?&NetworkIO::OldCopyWithXYTranspose:&NetworkIO::OldCopyWithXReversal;
      F neu=k?&NetworkIO::CopyWithXYTranspose:&NetworkIO::CopyWithXReversal;
      std::vector<double> a,b;for(int rep=0;rep<5;rep++){if(rep%2){b.push_back(time(neu));a.push_back(time(old));}else{a.push_back(time(old));b.push_back(time(neu));}}
      std::sort(a.begin(),a.end());std::sort(b.begin(),b.end());
      std::printf("%s %dx%d features=%d %s old=%.2f new=%.2f speedup=%.2fx\n",k?"transpose":"reverse",shape.first,shape.second,n,im?"int8":"float",a[2],b[2],a[2]/b[2]);
    }
  }
}
