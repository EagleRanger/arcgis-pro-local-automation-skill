"""Approved green terrain renderer: DEM, degrees slope, 0..255 native hillshade."""
from pathlib import Path
import json
import numpy as np
from scipy.ndimage import gaussian_filter

def render(dem, slope_degrees, hillshade_255, valid=None, preset=None):
    if preset is None:
        preset=json.loads(Path(__file__).with_name('preset.json').read_text(encoding='utf-8'))
    z=np.asarray(dem,dtype='float32');s=np.asarray(slope_degrees,dtype='float32');hs=np.asarray(hillshade_255,dtype='float32')/255
    if valid is None:valid=(z>-1000)&np.isfinite(z)
    valid=np.asarray(valid,dtype=bool)
    assert z.shape==s.shape==hs.shape==valid.shape
    cfg=preset['render']
    def smooth(a,k):return gaussian_filter(np.where(valid,a,0),k)/np.maximum(gaussian_filter(valid.astype('float32'),k),.001)
    zz=smooth(z,cfg['height_sigma_cells']);ss=smooth(s,cfg['slope_sigma_cells']);hh=smooth(hs,cfg['hillshade_sigma_cells'])
    gentle=np.clip((cfg['gentle_slope_upper_deg']-ss)/cfg['gentle_slope_transition_deg'],0,1)
    height=np.maximum(zz,0)+np.clip(ss/cfg['slope_height_bias_max_m'],0,1)*cfg['slope_height_bias_max_m']
    shade=np.clip(1+cfg['shade_gain']*(hh-cfg['shade_neutral'])*(.2+.8*np.clip(ss/15,0,1)),cfg['shade_min'],cfg['shade_max'])
    colours=np.array([[int(x[j:j+2],16) for j in (1,3,5)] for x in preset['palette']],dtype='float32')
    weight=cfg['white_weight_max']*gentle
    rgb=np.empty((3,*z.shape),dtype='uint8')
    for band in range(3):
        raw=np.interp(height,preset['height_stops_m'],colours[:,band])
        raw=raw*(1-weight)+cfg['white_target'][band]*weight
        rgb[band]=np.where(valid,np.clip(raw*shade,1,255),0).astype('uint8')
    return rgb
