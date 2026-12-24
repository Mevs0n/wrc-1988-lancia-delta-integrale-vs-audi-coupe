"""What a stage is made from, from two open sources that need no key.
   python fetch.py dem  54.32 -.84 dem.npz                 heights around a place (latitude, longitude): Terrain Tiles on AWS, about 3 m per pixel, from the best open survey of each country
   python fetch.py view 43.963 7.72 view.npz               the same as far as the horizon, about 50 m per pixel, for the mountains in the sky
   python fetch.py roads -.87 54.30 -.81 54.34 roads.parquet       every road in a box (west, south, east, north): OpenStreetMap by way of Overture Maps; needs pyarrow
   python fetch.py bare dem.npz ground.npz                 only north of 60 degrees: takes the trees away, which the heights contain there
Both have to be named in CREDITS.md."""
import http.client, io, math, re, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
import numpy as np
Z, HALF = 15, (1900, 2700)                                                                     # level of the tiles; metres to the east and west, north and south
OVERTURE = "https://overturemaps-us-west-2.s3.amazonaws.com/"
def get(url, **head):
    for k in range(4):                                                                        # a transfer that breaks off is asked for again
        try: return urllib.request.urlopen(urllib.request.Request(url, headers=head), timeout=60).read()
        except (http.client.IncompleteRead, ConnectionError):
            if k == 3: raise


def view(lat, lon, out): dem(lat, lon, out, 11, (38000, 38000))
def dem(lat, lon, out, Z=Z, HALF=HALF):
    from PIL import Image
    n = 2 ** Z; ky = 111195.0; kx = ky * math.cos(math.radians(lat)); px = lambda a, b: ((b + 180) / 360 * n, (1 - math.asinh(math.tan(math.radians(a))) / math.pi) / 2 * n); (x0, y0), (x1, y1) = px(lat + HALF[1] / ky, lon - HALF[0] / kx), px(lat - HALF[1] / ky, lon + HALF[0] / kx); X, Y = range(int(x0), int(x1) + 1), range(int(y0), int(y1) + 1)
    def tile(q): a = np.asarray(Image.open(io.BytesIO(get(f"https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{Z}/{q[0]}/{q[1]}.png"))).convert("RGB")).astype(float); return a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768
    with ThreadPoolExecutor(8) as ex: T = list(ex.map(tile, [(x, y) for y in Y for x in X]))
    D = np.concatenate([np.concatenate(T[i * len(X):(i + 1) * len(X)], 1) for i in range(len(Y))]); np.savez(out, D=D, X0=X[0], Y0=Y[0], Z=Z); print(D.shape, f"{D.min():.0f} … {D.max():.0f} m")

def bare(npz, out, wide=45.0, smooth=11.0):
    """North of 60 degrees the heights are those of the tree tops (ArcticDEM, seen from satellites). The lowest places of `wide` metres are the ground, what stands on them is taken away."""
    from scipy.ndimage import gaussian_filter, grey_opening
    z = dict(np.load(npz)); k = 2 ** int(z["Z"]); lat = math.atan(math.sinh(math.pi * (1 - 2 * (int(z["Y0"]) + z["D"].shape[0] / 512) / k))); px = 40075016 * math.cos(lat) / k / 256; n = int(wide / px) | 1; D = gaussian_filter(grey_opening(z["D"].astype(float), (n, n)), smooth / px); print(f"{px:.2f} m a pixel, taken away {(z['D'] - D).mean():.1f} m on average"); np.savez(out, **{**z, "D": D})


class Remote(io.RawIOBase):
    """A file on the web of which only the needed pieces are read."""
    def __init__(f, url, size): f.url, f.size, f.at = url, size, 0
    def seekable(f): return True
    def readable(f): return True
    def tell(f): return f.at
    def seek(f, to, whence=0): f.at = (0, f.at, f.size)[whence] + to; return f.at
    def read(f, n=-1):
        n = f.size - f.at if n < 0 else n; b = get(f.url, Range=f"bytes={f.at}-{f.at + n - 1}") if n else b""; f.at += len(b); return b


def roads(west, south, east, north, out): overture("theme=transportation/type=segment/", ["id", "geometry", "bbox", "class", "names", "road_surface"], west, south, east, north, out)
def cover(west, south, east, north, out): overture("theme=base/type=land_cover/", ["geometry", "bbox", "subtype", "cartography"], west, south, east, north, out)
def overture(kind, columns, west, south, east, north, out):
    import pyarrow as pa, pyarrow.compute as pc, pyarrow.parquet as pq
    ls = lambda q: get(OVERTURE + "?list-type=2&" + q).decode(); release = sorted(re.findall(r"<Prefix>(release/[\d.-]+/)</Prefix>", ls("delimiter=/&prefix=release/")))[-1]; files = re.findall(r"<Key>(.*?)</Key>.*?<Size>(\d+)</Size>", ls(f"prefix={release}{kind}")); print(release, len(files), "files")
    def one(q):
        f = pq.ParquetFile(Remote(OVERTURE + q[0], int(q[1]))); m = f.metadata; at = {m.schema.column(i).path: i for i in range(m.num_columns)}; low = lambda g, c: m.row_group(g).column(at["bbox." + c]).statistics.min; high = lambda g, c: m.row_group(g).column(at["bbox." + c]).statistics.max
        g = [g for g in range(m.num_row_groups) if low(g, "xmin") <= east and high(g, "xmax") >= west and low(g, "ymin") <= north and high(g, "ymax") >= south]
        if not g: return None
        t = f.read_row_groups(g, columns=columns); b = t["bbox"].combine_chunks(); return t.filter(pc.and_(pc.and_(pc.less(b.field("xmin"), east), pc.greater(b.field("xmax"), west)), pc.and_(pc.less(b.field("ymin"), north), pc.greater(b.field("ymax"), south))))
    with ThreadPoolExecutor(24) as ex: T = [t for t in ex.map(one, files) if t is not None and len(t)]
    t = pa.concat_tables(T); pq.write_table(t, out); print(len(t), "things")


if __name__ == "__main__" and sys.argv[1] == "bare": bare(*sys.argv[2:4])
elif __name__ == "__main__": dict(dem=dem, view=view, roads=roads, cover=cover)[sys.argv[1]](*map(float, sys.argv[2:-1]), sys.argv[-1])
