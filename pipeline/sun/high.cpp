// Share of the sun that comes through the wood, for a box in the frame of the sun (frame.py). Called by high.py.
// Every shape becomes a grid of leaf area, all plants of the stage are laid into one grid over the land (k = area that stops light per cubic metre), and rays walk through it.
//   high DIR layers step  boxes...   one line per job on stdin: out hidden squat | dir(3) right(2) ahead(2) | u0 a0 u1 a1 nu na | land box(4) nu na file | rays
#include <atomic>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <fstream>
#include <iostream>
#include <string>
#include <thread>
#include <vector>
using namespace std; using F = float;
template <class T> vector<T> load(const string& p) { ifstream f(p, ios::binary | ios::ate); if (!f) { cerr << "no " << p << "\n"; exit(1); } vector<T> v(f.tellg() / sizeof(T)); f.seekg(0); f.read((char*)v.data(), v.size() * sizeof(T)); return v; }
template <class G> void parallel(int n, G g) { int k = max(1u, thread::hardware_concurrency()); vector<thread> t; atomic_int at{0}; for (int i = 0; i < k; i++) t.emplace_back([&] { for (int j; (j = at++) < n;) g(j); }); for (auto& x : t) x.join(); }

const F CLUMP = getenv("CLUMP") ? atof(getenv("CLUMP")) : .5, LEAF = .5f * CLUMP, BARK = .25;      // mean shadow of a leaf that may lie in any direction, of a closed surface; leaves hide behind each other inside of a cell
const F SHAPE = .35, CELL = .5;                   // metres
struct Blob { F x, y, z, a; };                    // place in the plant, area of its shadow
struct Shape { int grows = 0; vector<Blob> b; F height = 0; };
struct Inst { F x, y, z; uint32_t w; };
struct Land { F u0, a0, u1, a1; int nu, na; vector<F> z; F rx, ry, ax, ay;
  F at(F x, F y) const { F u = ((x * rx + y * ry) - u0) / (u1 - u0) * nu - .5f, a = ((x * ax + y * ay) - a0) / (a1 - a0) * na - .5f; u = min(max(u, 0.f), nu - 1.001f); a = min(max(a, 0.f), na - 1.001f); int i = u, j = a; F f = u - i, g = a - j; const F* p = &z[j * nu + i]; return (p[0] * (1 - f) + p[1] * f) * (1 - g) + (p[nu] * (1 - f) + p[nu + 1] * f) * g; } };
/** The same places are free of trees in the picture (scatter_cull.wgsl), in the physics (laid.ts) and here. */
bool hidden(F x, F y, F share) { int32_t i = floor(x / 2), j = floor(y / 2); uint32_t h = uint32_t(i) * 374761393u + uint32_t(j) * 668265263u; h = (h ^ h >> 13) * 1274126177u; return F((h ^ h >> 16) >> 8) / 16777216.f < share; }

int main(int c, char** v) {
  string D = v[1]; int layers = atoi(v[2]); F step = atof(v[3]);
  auto vb = load<uint8_t>(D + "/vb"); auto ib = load<uint32_t>(D + "/ib"); auto in = load<Inst>(D + "/inst"); vector<Shape> S(256); ifstream P(D + "/parts.txt"); string tag; int id, g, np; F lo[3], sz[3];
  while (P >> tag >> id >> g >> lo[0] >> lo[1] >> lo[2] >> sz[0] >> sz[1] >> sz[2] >> np) {
    int n[3]; for (int k = 0; k < 3; k++) n[k] = max(1, int(ceil(sz[k] / SHAPE))); vector<F> q(n[0] * n[1] * n[2]);
    for (; np--;) { size_t first, count; int leaf; P >> first >> count >> leaf; for (size_t t = first; t + 2 < first + count; t += 3) { F p[3][3]; for (int e = 0; e < 3; e++) { auto w = (const uint16_t*)&vb[size_t(ib[t + e]) * 20]; for (int k = 0; k < 3; k++) p[e][k] = w[k] / 65535.f * sz[k]; }
      F a[3], b[3]; for (int k = 0; k < 3; k++) { a[k] = p[1][k] - p[0][k]; b[k] = p[2][k] - p[0][k]; } F area = .5f * sqrt(pow(a[1] * b[2] - a[2] * b[1], 2) + pow(a[2] * b[0] - a[0] * b[2], 2) + pow(a[0] * b[1] - a[1] * b[0], 2)); int m[3]; for (int k = 0; k < 3; k++) m[k] = min(n[k] - 1, int((p[0][k] + p[1][k] + p[2][k]) / 3 / SHAPE)); q[(m[2] * n[1] + m[1]) * n[0] + m[0]] += area * (leaf ? LEAF : BARK); } }
    Shape& s = S[id]; s.grows = g; s.height = sz[2]; for (int z = 0; z < n[2]; z++) for (int y = 0; y < n[1]; y++) for (int x = 0; x < n[0]; x++) if (F a = q[(z * n[1] + y) * n[0] + x]; a > 1e-5) s.b.push_back({lo[0] + (x + .5f) * SHAPE, lo[1] + (y + .5f) * SHAPE, lo[2] + (z + .5f) * SHAPE, a});
  }
  string out, lf; F hide, squat;
  while (cin >> out >> hide >> squat) {
    F d[3], r[2], h[2], B[4]; int nu, na, rays; Land L; cin >> d[0] >> d[1] >> d[2] >> r[0] >> r[1] >> h[0] >> h[1]; for (F& x : B) cin >> x; cin >> nu >> na; F lr[4]; cin >> L.u0 >> L.a0 >> L.u1 >> L.a1 >> L.nu >> L.na >> lf; for (F& x : lr) cin >> x; cin >> rays; L.rx = lr[0]; L.ry = lr[1]; L.ax = lr[2]; L.ay = lr[3]; L.z = load<F>(lf);
    F x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9; for (auto& i : in) if (S[i.w >> 24].b.size()) { x0 = min(x0, i.x); x1 = max(x1, i.x); y0 = min(y0, i.y); y1 = max(y1, i.y); } x0 -= 8; y0 -= 8; int X = (x1 + 8 - x0) / CELL + 1, Y = (y1 + 8 - y0) / CELL + 1, Z = 26 / CELL; vector<F> K(size_t(X) * Y * Z);
    size_t n = 0; for (auto& i : in) { const Shape& s = S[i.w >> 24]; if (s.b.empty()) continue; if (s.grows && hidden(i.x, i.y, hide)) continue; n++; F sc = ((i.w >> 8) & 255) * .01f, t = (i.w & 255) * F(M_PI / 128), co = cos(t), si = sin(t), low = i.z - L.at(i.x, i.y); bool flat = s.grows && s.height > 6; F fz = flat ? 1 - .5f * squat : 1, fx = flat ? 1 + .5f * squat : 1;
      for (auto& b : s.b) { F x = i.x + (b.x * co - b.y * si) * sc * fx, y = i.y + (b.x * si + b.y * co) * sc * fx, z = low + b.z * sc * fz; int p = (x - x0) / CELL, q = (y - y0) / CELL, k = max(z, 0.f) / CELL; if (p < 0 || q < 0 || p >= X || q >= Y || k >= Z) continue; K[(size_t(k) * Y + q) * X + p] += b.a * sc * sc * fx * (fx + fz) / 2 / (CELL * CELL * CELL); } }
    vector<uint8_t> O(size_t(layers) * na * nu); double sum = 0; const F over = 26, st = .6f;
    parallel(na, [&](int j) { uint32_t R = j * 7919 + 17; auto rnd = [&] { R ^= R << 13; R ^= R >> 17; R ^= R << 5; return (R >> 8) / 16777216.f; };
      for (int i = 0; i < nu; i++) for (int l = 0; l < layers; l++) { F hgt = exp(step * l) - 1, got = 0; for (int k = 0; k < rays; k++) { F u = B[0] + (i + rnd()) / nu * (B[2] - B[0]), a = B[1] + (j + rnd()) / na * (B[3] - B[1]), x = u * r[0] + a * h[0], y = u * r[1] + a * h[1], z = L.at(x, y) + hgt; F w = rnd() * 6.2832f, q = sqrt(rnd()) * .014f, dx = d[0] + r[0] * q * cos(w), dy = d[1] + r[1] * q * cos(w), dz = d[2] + q * sin(w); F tau = 0, s = st * rnd();
          for (; tau < 7 && s < 260; s += st) { F X_ = x + dx * s, Y_ = y + dy * s, up = z + dz * s - L.at(X_, Y_); if (up > over) break; if (up < -.4f) { tau = 9; break; } int p = (X_ - x0) / CELL, m = (Y_ - y0) / CELL, e = max(up, 0.f) / CELL; if (p >= 0 && m >= 0 && p < X && m < Y && e < Z) tau += K[(size_t(e) * Y + m) * X + p] * st; } got += exp(-tau); }
        O[(size_t(l) * na + j) * nu + i] = uint8_t(got / rays * 255 + .5f); } });
    for (auto x : O) sum += x; ofstream(out, ios::binary).write((char*)O.data(), O.size()); cerr << out << ": " << n << " plants, mean " << sum / O.size() / 255 << "\n";
  }
}
