"""Orthographic UV/depth renderer for private donor asset identification."""
import numpy as np
from PIL import Image


def render(parts, texture, width=480, height=760, axes=(0, 2, 1), flip_y=True):
    positions = [p['positions'][:, axes].astype(np.float64) for p in parts]
    if flip_y:
        for pos in positions:
            pos[:, 1] *= -1
    used = np.concatenate([v[np.unique(p['faces'])] for p, v in zip(parts, positions)])
    center = (used.min(0) + used.max(0))/2
    extent = np.ptp(used, axis=0)
    scale = min((width-32)/max(extent[0], .001), (height-32)/max(extent[1], .001))
    pixels = np.full((height, width, 3), [226,230,234], dtype=np.uint8)
    depth = np.full((height, width), -np.inf)
    atlas = np.asarray(texture.convert('RGBA'))
    for part, pos in zip(parts, positions):
        pos -= center
        projected = pos.copy()
        projected[:, 0] = width/2 + pos[:, 0]*scale
        projected[:, 1] = height/2 - pos[:, 1]*scale
        for face in part['faces']:
            tri = projected[face]
            low = np.maximum([0,0], np.floor(tri[:,:2].min(0))).astype(int)
            high = np.minimum([width-1,height-1], np.ceil(tri[:,:2].max(0))).astype(int)
            if np.any(high < low):
                continue
            x, y = np.meshgrid(np.arange(low[0],high[0]+1)+.5, np.arange(low[1],high[1]+1)+.5)
            a,b,c = tri
            divisor = (b[1]-c[1])*(a[0]-c[0]) + (c[0]-b[0])*(a[1]-c[1])
            if abs(divisor) < 1e-9:
                continue
            wa = ((b[1]-c[1])*(x-c[0])+(c[0]-b[0])*(y-c[1]))/divisor
            wb = ((c[1]-a[1])*(x-c[0])+(a[0]-c[0])*(y-c[1]))/divisor
            wc = 1-wa-wb
            z = wa*a[2]+wb*b[2]+wc*c[2]
            window = np.s_[low[1]:high[1]+1,low[0]:high[0]+1]
            mask = (wa >= -1e-6)&(wb >= -1e-6)&(wc >= -1e-6)&(z > depth[window])
            uv = part['uv'][face]
            u = (wa*uv[0,0]+wb*uv[1,0]+wc*uv[2,0]) % 1
            v = (wa*uv[0,1]+wb*uv[1,1]+wc*uv[2,1]) % 1
            sampled = atlas[np.minimum((v*atlas.shape[0]).astype(int),atlas.shape[0]-1),
                            np.minimum((u*atlas.shape[1]).astype(int),atlas.shape[1]-1)]
            mask &= sampled[:,:,3] >= 128
            normal = np.cross(pos[face[1]]-pos[face[0]],pos[face[2]]-pos[face[0]])
            shade = .7 + .3*abs(normal[2])/max(np.linalg.norm(normal),1e-9)
            color = np.clip(sampled[:,:,:3]*shade,0,255).astype(np.uint8)
            pixels[window][mask] = color[mask]
            depth[window][mask] = z[mask]
    return Image.fromarray(pixels)
