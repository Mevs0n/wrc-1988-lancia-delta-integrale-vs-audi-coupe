// Eight pictures of a plant from the side, for its impostor. Reads triangles with everything the shader needs, writes colour, normal, light, translucency, roughness, depth and coverage.
//   shoot in.bin twigs.bin barks.bin out.bin
// in.bin: int32 triangles, w, h, supersampling; float half width, foot, metres per pixel in height, azimuth of the first picture; then 3 corners x 16 floats: place 3, normal 3, colour 3 (linear), light, translucency, roughness, u, v, layer (-1 leaf, 0..7 bark, 100 card, 101 card of a broad-leaved tree: its crown is lit as a whole), second layer
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <vector>
using std::vector; struct V3 { float x, y, z; };
static inline V3 operator+(V3 a, V3 b) { return {a.x + b.x, a.y + b.y, a.z + b.z}; } static inline V3 operator*(V3 a, float k) { return {a.x * k, a.y * k, a.z * k}; } static inline V3 operator-(V3 a, V3 b) { return a + b * -1; }
static inline float dot(V3 a, V3 b) { return a.x * b.x + a.y * b.y + a.z * b.z; } static inline V3 cross(V3 a, V3 b) { return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x}; } static inline V3 unit(V3 a) { return a * (1 / std::sqrt(dot(a, a) + 1e-20f)); }
struct C { float p[16]; }; template <class T> static void rd(FILE *f, T *p, size_t n) { if (fread(p, sizeof(T), n, f) != n) { fprintf(stderr, "short file\n"); _Exit(1); } }
int main(int, char **a) {
  FILE *f = fopen(a[1], "rb"); int H[4]; float S[4]; rd(f, H, 4); rd(f, S, 4); vector<C> c(H[0] * 3); rd(f, c.data(), c.size()); fclose(f);
  const int TN = 1024, BN = 256; vector<float> tw(TN * TN * 8), bk(8 * BN * BN * 3); f = fopen(a[2], "rb"); rd(f, tw.data(), tw.size()); fclose(f); f = fopen(a[3], "rb"); rd(f, bk.data(), bk.size()); fclose(f);
  const int second[8] = {6, 2, 2, 4, 4, 6, 6, 6}; const float ratio[8][2] = {{1.1f, 1.24f}, {1, 1}, {1, 1}, {1, 1}, {1, 1}, {3.64f, 3.64f}, {1, 1}, {1.2f, 1.2f}};
  auto bark = [&](int l, float u, float v, int k) { int i = int((u - std::floor(u)) * BN) % BN, j = int((v - std::floor(v)) * BN) % BN; return bk[((l * BN + j) * BN + i) * 3 + k]; };
  const int q = H[3], w = H[1] * q, h = H[2] * q; FILE *o = fopen(a[4], "wb"); const float pz = S[2] / q, px = 2 * S[0] / w;
  for (int view = 0; view < 8; view++) {
    float az = S[3] + view * float(M_PI) / 4; V3 fw = {std::cos(az), std::sin(az), 0}, rt = {-fw.y, fw.x, 0}, up = {0, 0, 1}; vector<float> z(w * h, -1e9f), g(size_t(w) * h * 10, 0.f);
    for (int t = 0; t < H[0]; t++) {
      const float *A[3] = {c[t * 3].p, c[t * 3 + 1].p, c[t * 3 + 2].p}; float X[3], Y[3], Z[3]; for (int k = 0; k < 3; k++) { V3 p = {A[k][0], A[k][1], A[k][2]}; X[k] = (dot(p, rt) + S[0]) / px; Y[k] = h - (p.z - S[1]) / pz; Z[k] = dot(p, fw); }
      float D = (X[1] - X[0]) * (Y[2] - Y[0]) - (Y[1] - Y[0]) * (X[2] - X[0]); if (std::fabs(D) < 1e-7f) continue; int x0 = std::max(0, int(std::min(X[0], std::min(X[1], X[2])))), x1 = std::min(w - 1, int(std::max(X[0], std::max(X[1], X[2])))), y0 = std::max(0, int(std::min(Y[0], std::min(Y[1], Y[2])))), y1 = std::min(h - 1, int(std::max(Y[0], std::max(Y[1], Y[2]))));
      int layer = int(std::lround(A[0][14])); V3 e1 = {A[1][0] - A[0][0], A[1][1] - A[0][1], A[1][2] - A[0][2]}, e2 = {A[2][0] - A[0][0], A[2][1] - A[0][1], A[2][2] - A[0][2]}, gn = unit(cross(e1, e2)); if (dot(gn, fw) < 0) gn = gn * -1; V3 T{}, B{};
      if (layer >= 100) { float du1 = A[1][12] - A[0][12], dv1 = A[1][13] - A[0][13], du2 = A[2][12] - A[0][12], dv2 = A[2][13] - A[0][13], r = du1 * dv2 - du2 * dv1; r = std::fabs(r) < 1e-12f ? 0 : 1 / r; T = unit((e1 * dv2 - e2 * dv1) * r); B = unit((e1 * du2 - e2 * du1) * r); /* B points up in the picture (v runs down) */ }
      for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x++) {
        float fx = x + .5f, fy = y + .5f, b1 = ((fx - X[0]) * (Y[2] - Y[0]) - (fy - Y[0]) * (X[2] - X[0])) / D, b2 = ((X[1] - X[0]) * (fy - Y[0]) - (Y[1] - Y[0]) * (fx - X[0])) / D, b0 = 1 - b1 - b2; if (b0 < 0 || b1 < 0 || b2 < 0) continue;
        float zz = b0 * Z[0] + b1 * Z[1] + b2 * Z[2]; int i = y * w + x; if (zz <= z[i]) continue; float v[16]; for (int k = 0; k < 16; k++) v[k] = b0 * A[0][k] + b1 * A[1][k] + b2 * A[2][k];
        V3 n = unit({v[3], v[4], v[5]}); float co[3] = {v[6], v[7], v[8]}, light = v[9], tr = v[10];
        if (layer >= 100) { int u = std::min(TN - 1, std::max(0, int(v[12] * TN))), k = std::min(TN - 1, std::max(0, int(v[13] * TN))); const float *s = &tw[(size_t(k) * TN + u) * 8]; if (s[3] < .42f) continue; for (int j = 0; j < 3; j++) co[j] *= s[j]; float nz = std::sqrt(std::max(0.f, 1 - s[4] * s[4] - s[5] * s[5])); V3 l = T * s[4] + B * s[5] + gn * nz; n = unit(l + n * (layer == 100 ? .43f : 1.1f)); tr *= s[6]; light *= .35f + .75f * s[7]; }
        else if (layer >= 0 && layer < 8) { float m = v[15]; int l2 = second[layer]; for (int j = 0; j < 3; j++) co[j] *= 2 * (bark(layer, v[12], v[13], j) * (1 - m) + bark(l2, v[12] * ratio[layer][0], v[13] * ratio[layer][1], j) * m); }
        if (layer < 100 && dot(n, fw) < 0) n = n * -1; z[i] = zz; float *p = &g[size_t(i) * 10]; p[0] = co[0]; p[1] = co[1]; p[2] = co[2]; p[3] = dot(n, rt); p[4] = n.z; p[5] = dot(n, fw); p[6] = light; p[7] = tr; p[8] = v[11]; p[9] = zz;
      }
    }
    vector<float> out(size_t(H[1]) * H[2] * 11, 0.f);
    for (int y = 0; y < H[2]; y++) for (int x = 0; x < H[1]; x++) { float *r = &out[(size_t(y) * H[1] + x) * 11], n = 0, L = 0; for (int j = 0; j < q * q; j++) { int i = (y * q + j / q) * w + x * q + j % q; if (z[i] < -1e8f) continue; const float *p = &g[size_t(i) * 10]; n++; L += p[6]; for (int k = 0; k < 3; k++) r[k] += p[k] * p[6]; for (int k = 3; k < 10; k++) r[k] += p[k]; } if (n > 0) { for (int k = 0; k < 3; k++) r[k] /= L + 1e-9f; for (int k = 3; k < 10; k++) r[k] /= n; r[10] = n / (q * q); } }
    fwrite(out.data(), 4, out.size(), o);
  }
  fclose(o);
}
