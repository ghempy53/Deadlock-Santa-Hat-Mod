#include <cmath>
#include <algorithm>
#include <numeric>
#include <vector>

using namespace std;
struct V {
    double v[3];
    inline double operator[](int i) const { return v[i]; }
    inline double& operator[](int i) { return v[i]; }
    V operator+(const V& b)const{return {v[0]+b[0],v[1]+b[1],v[2]+b[2]};}
    V operator-(const V& b)const{return {v[0]-b[0],v[1]-b[1],v[2]-b[2]};}
    V operator*(double t)const{return {v[0]*t,v[1]*t,v[2]*t};}
};
struct AABB {
    V low={1e15,1e15,1e15};
    V high={-1e15,-1e15,-1e15};
    inline void add(const V& p){for(int i=0;i<3;i++){low[i]=min(low[i],p[i]); high[i]=max(high[i],p[i]);}}
    inline bool overlap(const AABB& b)const{
        return low[0]<=b.high[0] && high[0]>=b.low[0] && low[1]<=b.high[1] && high[1]>=b.low[1] && low[2]<=b.high[2] && high[2]>=b.low[2];
    }
};
inline double dot(const V& a,const V& b){ return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]; }
inline V cross(const V& a,const V& b){ return {a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]}; }
struct Tri {
    V p[3];
    inline AABB bounds()const{AABB b;for(auto& a:p)b.add(a);return b;}
    inline bool test(const V& a, const V& b, V* position=nullptr)const{
        V d=b-a,u=p[1]-p[0],v=p[2]-p[0],q=cross(d,v);
        double det=dot(u,q);
        if (fabs(det)<1.e-15) return false;
        V r=a-p[0];double s=dot(r,q)/det;
        if(s<0 || s>1)return false;
        V h=cross(r,u);double t=dot(d,h)/det;
        if(t<0 || s+t>1)return false;
        double dist=dot(v,h)/det;
        if(!(dist>0. && dist<1.)) return false;
        if(position) *position=a+d*dist;
        return true;
    }
    inline bool hits(const Tri& other)const{
        for(int i=0;i<3;i++) if(test(other.p[i],other.p[(i+1)%3])||other.test(p[i],p[(i+1)%3]))return true;
        return false;
    }
};
struct Node { int first,last,l=-1,r=-1; AABB range; };
struct Tree {
    vector<Node> nodes;
    vector<Tri> tris;
    vector<AABB> boxes;
    vector<int> ids;
    int build(int a,int b){
        Node h; h.first=a;h.last=b;
        for(int i=a;i<b;i++){auto& box=boxes[ids[i]];h.range.add(box.low);h.range.add(box.high);}
        if (b-a>8) {
            V d=h.range.high-h.range.low;
            int dim=d[0]>d[1]?0:1;
            if(d[2]>d[dim])dim=2;
            int m=(a+b)/2;
            nth_element(ids.begin()+a,ids.begin()+m,ids.begin()+b,[&](int i,int j){return boxes[i].low[dim]+boxes[i].high[dim]<boxes[j].low[dim]+boxes[j].high[dim];});
            h.l=build(a,m); h.r=build(m,b);
        }
        nodes.push_back(h);
        return (int)nodes.size()-1;
    }
    explicit Tree(const Tri* t,int n):tris(t,t+n),boxes(n),ids(n){
        for(int i=0;i<n;i++){boxes[i]=tris[i].bounds();ids[i]=i;}
        build(0,n);
    }
    int first(int id,const Tri& t,const AABB& b)const{
        auto& node=nodes[id];
        if(!node.range.overlap(b))return -1;
        if(node.l<0){
            for(int i=node.first;i<node.last;i++){
                int j=ids[i]; if(boxes[j].overlap(b) && tris[j].hits(t))return j;
            }
            return -1;
        }
        int k=first(node.l,t,b);return k>=0?k:first(node.r,t,b);
    }
};
extern "C" Tree* create(const Tri* t,int n){return new Tree(t,n);}
extern "C" void destroy(Tree* t){delete t;}
extern "C" void hit(Tree* tree, const V* v, const int* indices, int n, int* out){
    for(int i=0;i<n;i++){
        Tri t={v[indices[3*i]],v[indices[3*i+1]],v[indices[3*i+2]]};
        out[i]=tree->first(tree->nodes.size()-1,t,t.bounds());
    }
}
inline bool same_vertex(const Tri& a, const Tri& b){
    for(auto& u:a.p)for(auto& v:b.p) {
        auto d=u-v;
        if(dot(d,d)<1.e-14)return true;
    }
    return false;
}
int other(const Tree& tree,int i,int id){
    auto &a=tree.tris[i]; auto &b=tree.boxes[i]; auto& node=tree.nodes[id];
    if(!node.range.overlap(b))return -1;
    if (node.l<0) {
        for(int k=node.first;k<node.last;k++){
            int j=tree.ids[k]; if(i>=j || !tree.boxes[j].overlap(b))continue;
            auto& t=tree.tris[j];
            if(!same_vertex(a,t) && a.hits(t))return j;
        }
        return -1;
    }
    int k=other(tree,i,node.l);
    return k>=0?k:other(tree,i,node.r);
}
extern "C" void refit(Tree *t,const V* pos,const int* idx){
    for(int i=0;i<(int)t->tris.size();i++){
        t->tris[i]={pos[idx[3*i]],pos[idx[3*i+1]],pos[idx[3*i+2]]};
        t->boxes[i]=t->tris[i].bounds();
    }
    for(auto& h:t->nodes){
        h.range=AABB();
        if(h.l<0){
            for(int j=h.first;j<h.last;j++){auto& b=t->boxes[t->ids[j]];h.range.add(b.low);h.range.add(b.high);}
        } else {
            for(int j:{h.l,h.r}){auto& b=t->nodes[j].range;h.range.add(b.low);h.range.add(b.high);}
        }
    }
}
extern "C" void knot(Tree* t, int *out, int limit){
    int count=0;
    for(int i=0;i<(int)t->tris.size();i++){
        int j=other(*t,i,(int)t->nodes.size()-1);
        if(j>=0){
            if(count<limit){out[count*2+1]=i;out[count*2+2]=j;}
            count++;
        }
    }
    out[0]=count;
}

// Clip a ray to a node's box before checking its two-sided faces.
// The ray starts just outside the sample to avoid hitting its own edge.
static bool obscured(const Tree& tree, int id, V point, V dir) {
    const Node& node=tree.nodes[id];
    double lo=0,hi=1e6;
    for(int i=0;i<3;i++) {
        const double l=node.range.low[i]-point[i],h=node.range.high[i]-point[i];
        if(fabs(dir[i])<1e-14) {
            if(l>0 || h<0) return false;
        } else {
            double a=l/dir[i],b=h/dir[i];
            lo=max(lo,min(a,b));hi=min(hi,max(a,b));
            if(lo>hi) return false;
        }
    }
    if(node.l>=0)
        return obscured(tree,node.l,point,dir) || obscured(tree,node.r,point,dir);
    for(int k=node.first;k<node.last;k++) {
        const Tri& tri=tree.tris[tree.ids[k]];
        if(tri.test(point,point+dir*(hi+1.))) return true;
    }
    return false;
}

// For noncoplanar triangles their common chord has two endpoints.
// Use the farthest distinct pair to handle a hit on a shared edge.
static bool chord(const Tri& a,const Tri& b,V& start,V& delta) {
    V pts[6];
    int n=0;
    for(int i=0;i<3;i++) {
        int j=(i+1)%3;
        if(a.test(b.p[i],b.p[j],&pts[n])) ++n;
        if(b.test(a.p[i],a.p[j],&pts[n])) ++n;
    }
    double longest=1e-16;
    for(int i=0;i<n;i++) for(int j=0;j<i;j++) {
        V d=pts[j]-pts[i];
        if(dot(d,d)>longest) {
            start=pts[i];delta=d;longest=dot(d,d);
        }
    }
    return longest>1e-16;
}

struct ViewTest {
    const Tree& body;
    const Tree& hat;
    const V* directions;
    int count;
    double* sums;
    const unsigned char* selected;

    void measure(const Tri& cloth, const AABB& box, int id) const {
        const Node& node=body.nodes[id];
        if(!node.range.overlap(box))return;
        if(node.l>=0) {
            measure(cloth,box,node.l);measure(cloth,box,node.r);
            return;
        }
        for(int k=node.first;k<node.last;k++) {
            const int j=body.ids[k];
            // Limit which chords we count, retaining the entire body as an occluder.
            if(selected && !selected[j]) continue;
            V origin,d;
            if(!body.boxes[j].overlap(box) || !chord(cloth,body.tris[j],origin,d)) continue;
            const int steps=max(1,(int)ceil(sqrt(dot(d,d))/.15));
            for(int v=0;v<count;v++) {
                const V dir=directions[v];
                const double along=dot(d,dir);
                const double length=sqrt(max(0.,dot(d,d)-along*along))/steps;
                for(int s=0;s<steps;s++) {
                    V point=origin+d*((s+.5)/steps)+dir*1e-5;
                    if(!obscured(hat,(int)hat.nodes.size()-1,point,dir)
                       && !obscured(body,(int)body.nodes.size()-1,point,dir))
                        sums[v]+=length;
                }
            }
        }
    }
};

extern "C" void exposure(const Tree* body,const Tree* hat,const Tri* cloth,int n,
                         const V* directions,int views,double* sums,const unsigned char* selected) {
    ViewTest test{*body,*hat,directions,views,sums,selected};
    for(int i=0;i<n;i++)
        test.measure(cloth[i],cloth[i].bounds(),(int)body->nodes.size()-1);
}
