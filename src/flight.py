# SPDX-License-Identifier: MIT
"""One continuous aerial camera. Seconds, metres, heading, depression, focal length and roll.

XY is east/north in the model. Zero bearing looks north. The curve is shared
by Blender, the flight preview renderer and the map. No external spline module.
"""
from math import radians, sin, cos
import numpy as np

FPS = 60
KEYS = np.array([
    # second      east   north   up    yaw  tilt   mm    bank
    [ 0,          -931,   -91,  105,    9,   22, 29.0,  0.00],
    [ 5,          -927,    10,   60,   10,   20, 28.0, -0.23],
    [ 9,          -938,   100,   65,   19,   23, 27.0, -0.67],
    [13,          -939,   187,  106,   49,   33, 26.5, -1.80],
    [17,          -906,   240,  154,   87,   39, 26.0, -1.46],
    [21,          -824,   232,  179,  125,   34, 26.5, -0.87],
    [25,          -729,   133,  161,  143,   31, 28.0,  0.31],
    [29,          -663,    17,  128,  139,  33, 28.0,  0.98],
    [33,          -626,  -102,   98,  110,  35, 28.5,  1.67],
    [37,          -561,  -190,   92,   74,   30, 29.0,  1.00],
    [41,          -448,  -220,   82,   58,   26, 29.5,  0.18],
    [45,          -326,  -232,   79,   52,   28, 29.0,  0.00],
    [49,          -214,  -226,   71,   59,   26, 28.0, -0.62],
    [53,          -125,  -172,   87,   97,   28, 27.5, -1.93],
    [57,           -57,   -99,   96,  149,   29, 27.5, -1.35],
    [61,             7,   -74,   77,  183, 22.5, 28.0,  0.08],
    [65,            96,  -135,   80,  166,   26, 27.5,  1.66],
    [69,           167,  -244,   68,  155,  28, 28.0,  0.08],
    [73,           210,  -351,   58,  151,  23, 30.0, -0.53],
    [77,           279,  -426,   43,  158,   18, 32.0, -1.03],
    [80,           328,  -449,   34,  180, 15.6, 32.0, -1.32],
    [83,           369,  -462,   41,  205,   21, 31.0, -1.25],
    [87,           430,  -537,   98,  251,   32, 29.0, -1.75],
    [91,           500,  -660,  217,  293,   29, 27.0, -0.88],
    [96,           560,  -827,  405,  309,   31, 25.0,  0.00],
    [100,           568,  -889,  465,  312, 32.4, 24.0,  0.00],
], dtype=np.float64)
DURATION = float(KEYS[-1,0])
FRAMES = int(round(DURATION*FPS))


def second_derivatives(keys):
    t = keys[:,0]
    p = keys[:,1:]
    h = np.diff(t)
    secant = np.diff(p,axis=0) / h[:,None]
    a = np.zeros((len(t),len(t)))
    b = np.zeros_like(p)
    i = np.arange(1,len(t)-1)
    a[i,i-1],a[i,i+1] = h[:-1],h[1:]
    a[i,i] = 2*(h[:-1]+h[1:])
    b[i] = 6*np.diff(secant,axis=0)
    a[0,:2] = [2*h[0],h[0]]
    a[-1,-2:] = [h[-1],2*h[-1]]
    b[0] = 6*(secant[0]-np.array([.8,12.,-3.,0.,0.,0.,0.]))
    b[-1] = 6*(np.array([-.45,-3.,3.,.17,.05,0.,0.])-secant[-1])
    return np.linalg.solve(a,b)


M = second_derivatives(KEYS)


def sample(s):
    """Return a continuous C2 pose for each time, without focal-length steps."""
    i = np.clip(np.searchsorted(KEYS[:,0],s)-1,0,len(KEYS)-2)
    a,b = KEYS[i],KEYS[i+1]
    h = b[0]-a[0]
    v = (s-a[0])/h
    u = 1-v
    return a[1:]*u+b[1:]*v + h*h/6*((u**3-u)*M[i]+(v**3-v)*M[i+1])


def pose(seconds):
    x,y,z,heading,pitch,mm,bank = sample(seconds)
    h,p,r = map(radians,(heading,pitch,bank))
    right = np.array([cos(h),-sin(h),0.])
    forward = np.array([sin(h)*cos(p),cos(h)*cos(p),-sin(p)])
    up = np.cross(right,forward)
    return np.array([x,y,z]), np.stack([right*cos(r)+up*sin(r), up*cos(r)-right*sin(r), forward]), mm


def projection(seconds):
    eye,basis,mm = pose(seconds)
    camera = np.column_stack((basis,-basis@eye))
    camera[0] *= mm/18.
    camera[1] *= mm/18.*16/9
    return camera,eye


if __name__=='__main__':
    p = np.stack([sample(t/FPS)for t in range(FRAMES)])
    assert np.isfinite(p).all()
    rate = np.diff(p,axis=0)*FPS
    print('Seconds / fps / frames',DURATION,FPS,FRAMES)
    print('Altitude, m',p[:,2].min(),p[:,2].max())
    print('Max speed, m/s',np.linalg.norm(rate[:,:3],axis=1).max())
    print('Peak rotation, degrees/s',np.abs(rate[:,3:5]).max(axis=0))
    print('Camera centre positions at 4-second intervals')
    for sec in range(0,int(DURATION)+1,4):
        e,b,f = pose(sec)
        target = e + b[2]*((e[2]-5)/-b[2,2])
        print(sec,e.round(0),target[:2].round(0))
