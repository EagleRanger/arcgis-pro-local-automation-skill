"""Reusable approved terrain recipe. Input aligned DEM, degrees slope, 0..255 hillshade."""
from pathlib import Path
import json
import numpy as np
from scipy.ndimage import gaussian_filter

def warm_adjust(rgb, warm_gain=.06, red_gain=.075):
    a=rgb.astype('float32')/255;v=a.max(axis=-1);lo=a.min(axis=-1);delta=v-lo;safe=np.maximum(delta,1e-6);sat=delta/np.maximum(v,1e-6)
    hue=np.zeros(v.shape,dtype='float32');r,g,b=np.moveaxis(a,-1,0)
    hue=np.where(v==r,(g-b)/safe%6,hue);hue=np.where((v==g)&(v!=r),(b-r)/safe+2,hue);hue=np.where((v==b)&(v!=r)&(v!=g),(r-g)/safe+4,hue)*60
    warm=np.clip((70-hue)/15,0,1);warm=warm*warm*(3-2*warm)*(sat>.12)
    red=np.clip((42-hue)/12,0,1);red=red*red*(3-2*red)*(sat>.12)
    new_v=np.minimum(v*(1+warm_gain*warm),1);new_sat=np.minimum(sat*(1+red_gain*red),.90)
    ratio=new_sat/np.maximum(sat,1e-6)
    out=new_v[...,None]*(1-(1-a/np.maximum(v[...,None],1e-6))*ratio[...,None])
    out=np.where((v>0)[...,None],out,0)
    return np.rint(np.clip(out*255,0,255)).astype('uint8')

def render(dem, slope_degrees, hillshade_255, valid=None, preset=None):
    if preset is None:
        preset=json.loads(Path(__file__).with_name('preset.json').read_text(encoding='utf-8'))
    z=np.asarray(dem,dtype='float32');s=np.asarray(slope_degrees,dtype='float32');hs=np.asarray(hillshade_255,dtype='float32')/255
    if valid is None: valid=(z>-1000)&np.isfinite(z)
    valid=np.asarray(valid,dtype=bool)
    assert z.shape==s.shape==hs.shape==valid.shape
    def smooth(a,k): return gaussian_filter(np.where(valid,a,0),k)/np.maximum(gaussian_filter(valid.astype('float32'),k),.001)
    cfg=preset['render']
    zz=smooth(z,cfg['height_sigma_cells']);ss=smooth(s,cfg['slope_sigma_cells']);hh=smooth(hs,cfg['hillshade_sigma_cells'])
    shade=np.clip(1+cfg['shade_gain']*(hh-cfg['shade_neutral'])*(.2+.8*np.clip(ss/15,0,1)),cfg['shade_min'],cfg['shade_max'])
    height=np.maximum(zz,0)+np.clip(ss/cfg['slope_height_bias_max_m'],0,1)*cfg['slope_height_bias_max_m']
    colours=np.array([[int(x[j:j+2],16) for j in (1,3,5)] for x in preset['palette']],dtype='float32')
    rgb=np.empty((3,*z.shape),dtype='uint8')
    for b in range(3):
        raw=np.interp(height,preset['height_stops_m'],colours[:,b])
        rgb[b]=np.where(valid,np.clip(raw*shade,1,255),0).astype('uint8')
    return np.moveaxis(warm_adjust(np.moveaxis(rgb,0,2),cfg['warm_value_gain'],cfg['red_orange_saturation_gain']),2,0)
