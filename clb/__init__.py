"""clb -- organ-level light budget for a cotton canopy.

The package answers one question per organ per day: how much of the direct beam
does this organ actually intercept, given the canopy's own self-shading?

    geometry  rules of the twin (mirrors GroIMP/cotton_param/Model.rgg)
    raster    instance-ID rasteriser, perspective (camera) or parallel (beam)
    solar     NOAA solar position and daily sun paths
    budget    beam dose per organ, band profiles, headline metrics
    scene     OBJ + organ metadata + camera poses for Blender
"""

__version__ = "0.1.0"

__all__ = ["geometry", "raster", "solar", "budget", "scene", "config", "experiments"]
