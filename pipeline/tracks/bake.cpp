// Light through a wood that is known as a density: leaves and twigs in cells that follow the ground, trunks as upright cylinders. Built and called by light.py.
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>
#include <omp.h>
namespace {
const uint8_t* vox; const float* ground; int nx, ny, nz; float ox, oy, dx, dz, unit; const float* sky; int sw, sh; float sun[3], glow[3];   // sun = direction, glow = its light on a plate that faces it / pi
struct Trunk { float x, y, r, lo, hi; }; std::vector<Trunk> trunks; std::vector<int> start; int tw, th; const float CELL = 2;
struct Rand { uint64_t s; explicit Rand(uint64_t k) : s(k * 0x9E3779B97F4A7C15ull + 1) {} float operator()() { s ^= s << 13; s ^= s >> 7; s ^= s << 17; return float(s >> 40) / 16777216.f; } };
inline float height(float x, float y) { float u = (x - ox) / dx - .5f, v = (y - oy) / dx - .5f; int i = std::clamp(int(u), 0, nx - 2), j = std::clamp(int(v), 0, ny - 2); float a = std::clamp(u - i, 0.f, 1.f), b = std::clamp(v - j, 0.f, 1.f); const float* p = ground + size_t(j) * nx + i; return (p[0] * (1 - a) + p[1] * a) * (1 - b) + (p[nx] * (1 - a) + p[nx + 1] * a) * b; }
struct Hit { bool solid; float t; };                                                     // solid = the ray ended on something
/** Marches from p along d. Leaves stop the ray with their probability (soft = false) or weaken `left`. */
Hit march(const float* p, const float* d, float far, Rand& r, bool soft, float& left) {
  left = 1; float tau = 0, end = soft ? 1e9f : -std::log(std::max(r(), 1e-6f)), t = .12f + .3f * r(), flat = std::sqrt(d[0] * d[0] + d[1] * d[1]);
  while (t < far) {
    float step = t < 12 ? .45f : t < 45 ? .8f : 1.6f, x = p[0] + d[0] * t, y = p[1] + d[1] * t, z = p[2] + d[2] * t; int i = int((x - ox) / dx), j = int((y - oy) / dx); if (i < 0 || j < 0 || i >= nx || j >= ny) break;
    float h = z - ground[size_t(j) * nx + i]; if (h < -.10f - .02f * t) { left = 0; return {true, t}; } if (h > nz * dz) { if (d[2] > .25f * flat) break; t += std::max(step, (h - nz * dz) * .7f); continue; }
    int k = std::clamp(int(h / dz), 0, nz - 1); tau += vox[(size_t(j) * nx + i) * nz + k] * unit * step; if (tau > end) return {true, t}; if (soft && tau > 7) { left = 0; return {true, t}; } t += step * (.85f + .3f * r());
  }
  left = soft ? std::exp(-tau) : 1; return {false, far};
}
/** Is a trunk in the way? */
bool trunk(const float* p, const float* d, float far) {
  float f = std::sqrt(d[0] * d[0] + d[1] * d[1]); if (f < 1e-4f) return false; float ux = d[0] / f, uy = d[1] / f, up = d[2] / f; int li = -1, lj = -1;
  for (float t = .02f; t < far; t += CELL * .5f) {
    int i = int((p[0] + ux * t - ox) / CELL), j = int((p[1] + uy * t - oy) / CELL); if (i == li && j == lj) continue; li = i; lj = j;
    for (int b = j - 1; b <= j + 1; b++) for (int a = i - 1; a <= i + 1; a++) { if (a < 0 || b < 0 || a >= tw || b >= th || (a != i && b != j)) continue; int c = b * tw + a; for (int q = start[c]; q < start[c + 1]; q++) { const Trunk& T = trunks[q]; float ex = T.x - p[0], ey = T.y - p[1], along = ex * ux + ey * uy, off = ex * uy - ey * ux, z = p[2] + along * up; if (along > T.r && along < far && z > T.lo && z < T.hi) { float w = T.r * (1.f - .75f * (z - T.lo) / (T.hi - T.lo)); if (off < w && off > -w) return true; } } }
  }
  return false;
}
inline void look(const float* d, float* c) { float u = .5f - std::atan2(d[1], d[0]) * .15915494f, v = .5f - std::asin(std::clamp(d[2], -1.f, 1.f)) * .31830989f; int i = std::clamp(int(u * sw), 0, sw - 1), j = std::clamp(int(v * sh), 0, sh - 1); const float* q = sky + (size_t(j) * sw + i) * 3; c[0] = q[0]; c[1] = q[1]; c[2] = q[2]; }
}
extern "C" {
void setup(const uint8_t* v, const float* g, int a, int b, int c, float X, float Y, float d, float e, float u, const float* S, int w, int h, const float* dir, const float* light, const float* T, int n) {
  vox = v; ground = g; nx = a; ny = b; nz = c; ox = X; oy = Y; dx = d; dz = e; unit = u; sky = S; sw = w; sh = h; for (int k = 0; k < 3; k++) { sun[k] = dir[k]; glow[k] = light[k]; }
  tw = int(nx * dx / CELL) + 1; th = int(ny * dx / CELL) + 1; start.assign(size_t(tw) * th + 1, 0); auto cell = [&](int i) { return std::clamp(int((T[i * 5 + 1] - Y) / CELL), 0, th - 1) * tw + std::clamp(int((T[i * 5] - X) / CELL), 0, tw - 1); }; for (int i = 0; i < n; i++) start[cell(i) + 1]++; for (size_t i = 1; i < start.size(); i++) start[i] += start[i - 1]; auto at = start; trunks.resize(n); for (int i = 0; i < n; i++) trunks[at[cell(i)]++] = {T[i * 5], T[i * 5 + 1], T[i * 5 + 2], T[i * 5 + 3], T[i * 5 + 4]};
}
/** Share of the sun's disc (radius in radians) that is seen from every point. */
void shade(int n, const float* P, int rays, float radius, float* out) {
  #pragma omp parallel for schedule(dynamic, 512)
  for (int i = 0; i < n; i++) { Rand r(i + 77); float s = 0; for (int k = 0; k < rays; k++) { float a = 6.2831853f * (k + r()) / rays, q = radius * std::sqrt((k + .5f) / rays), d[3] = {sun[0] + q * std::cos(a) * sun[1], sun[1] - q * std::cos(a) * sun[0], sun[2] + q * std::sin(a)}, left; if (trunk(P + 3 * i, d, 90)) continue; march(P + 3 * i, d, 160, r, true, left); s += left; } out[i] = s / rays; }
}
/** Light that arrives: at six plates (out 18 numbers: sides +X -X +Y -Y +Z -Z, irradiance / pi) or, up = 1, only at a plate that looks up (3 numbers). free = share of the open sky over that plate. */
void gather(int n, const float* P, int rays, int up, float* out, float* open) {
  const int m = up ? 3 : 18;
  #pragma omp parallel for schedule(dynamic, 128)
  for (int i = 0; i < n; i++) {
    Rand r(i + 5); float sum[18] = {0}, o = 0, turn = r() * 6.2831853f, shift = r();
    for (int k = 0; k < rays; k++) {
      float f = (k + shift) / rays, z = up ? std::sqrt(1 - f) : 1 - 2 * f, q = std::sqrt(std::max(0.f, 1 - z * z)), a = turn + k * 2.39996323f, d[3] = {q * std::cos(a), q * std::sin(a), z}, L[3], left; const float* p = P + 3 * i; Hit h = march(p, d, 130, r, false, left);
      if (!h.solid && z < .09f && z > -1) { h.solid = r() < .8f; h.t = 130; }              // behind the last trees that are known stand more of them
      if (h.solid) {
        float x = p[0] + d[0] * h.t, y = p[1] + d[1] * h.t, zz = p[2] + d[2] * h.t, g = height(x, y), e[3] = {x - d[0] * .3f, y - d[1] * .3f, std::max(zz, g) + .06f}, lit = 0; if (h.t < 120) { if (!trunk(e, sun, 50)) march(e, sun, 90, r, true, lit); }
        bool floor = zz < g + .25f; float day = floor ? .30f : .22f; const float leaf[3] = {.050f, .058f, .032f}, earth[3] = {.135f, .115f, .082f}; float face = floor ? sun[2] : .35f; float up_[3]; const float zen[3] = {0, 0, 1}; look(zen, up_); for (int c = 0; c < 3; c++) L[c] = (floor ? earth : leaf)[c] * (glow[c] * lit * face + up_[c] * 1.2f * day);
      } else { look(d, L); if (z > 0) o += up ? 1 : 2 * z; }
      if (up) for (int c = 0; c < 3; c++) sum[c] += L[c]; else for (int s = 0; s < 3; s++) { int j = 2 * s + (d[s] < 0); float w = std::fabs(d[s]) * 4; for (int c = 0; c < 3; c++) sum[j * 3 + c] += L[c] * w; }
    }
    for (int c = 0; c < m; c++) out[size_t(i) * m + c] = sum[c] / rays; if (open) open[i] = up ? o / rays : o * 2 / rays;
  }
}
}
