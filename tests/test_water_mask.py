from osgeo import gdal, osr

from hyp3_gamma import water_mask


gdal.UseExceptions()

TILE_PATH = '/vsicurl/https://asf-dem-west.s3.amazonaws.com/WATER_MASK/TILES/'


def test_coord_to_tile():
    case_1 = ((0, 0), 'n00e000.tif')
    case_2 = ((-179, 0), 'n00w180.tif')
    case_3 = ((179, 0), 'n00e175.tif')
    case_4 = ((55, -45), 's45e055.tif')
    case_5 = ((-45, 55), 'n55w045.tif')
    assert water_mask.coord_to_tile(case_1[0]) == case_1[1]
    assert water_mask.coord_to_tile(case_2[0]) == case_2[1]
    assert water_mask.coord_to_tile(case_3[0]) == case_3[1]
    assert water_mask.coord_to_tile(case_4[0]) == case_4[1]
    assert water_mask.coord_to_tile(case_5[0]) == case_5[1]


def test_get_tiles(test_data_dir):
    case_1 = (
        str(test_data_dir / 'water_mask_input.tif'),
        ['/vsicurl/https://asf-dem-west.s3.amazonaws.com/WATER_MASK/LAND_TILES/n15w100.tif'],
    )
    case_2 = (
        str(test_data_dir / 'test_geotiff.tif'),
        ['/vsicurl/https://asf-dem-west.s3.amazonaws.com/WATER_MASK/LAND_TILES/n30w120.tif'],
    )
    assert water_mask.get_tiles(case_1[0]) == case_1[1]
    assert water_mask.get_tiles(case_2[0]) == case_2[1]


def _create_utm_image(path, epsg, bounds):
    """Create a blank 1 km GeoTIFF covering bounds, given as (left, bottom, right, top) in meters."""
    left, bottom, right, top = bounds
    ds = gdal.GetDriverByName('GTiff').Create(path, (right - left) // 1000, (top - bottom) // 1000, 1)
    ds.SetGeoTransform((left, 1000, 0, top, 0, -1000))
    srs = osr.SpatialReference()
    srs.ImportFromEPSG(epsg)
    ds.SetProjection(srs.ExportToWkt())


def test_get_tiles_wider_than_one_tile(tmp_path):
    # Extent of S1A path 131 frame 363 over northern Alaska, about 7.5 degrees wide
    image = str(tmp_path / 'wide.tif')
    _create_utm_image(image, 32606, (318000, 7488000, 611000, 7730000))
    tiles = {tile.split('/')[-1] for tile in water_mask.get_tiles(image)}
    assert tiles == {'n65w155.tif', 'n65w150.tif', 'n65w145.tif'}


def test_get_tiles_antimeridian(tmp_path):
    # Crosses 180 degrees, and must not select every tile around the globe
    image = str(tmp_path / 'antimeridian.tif')
    _create_utm_image(image, 32601, (200000, 7250000, 480000, 7400000))
    tiles = {tile.split('/')[-1] for tile in water_mask.get_tiles(image)}
    assert tiles == {'n65e175.tif', 'n65w180.tif'}


def test_create_water_mask(tmp_path, test_data_dir):
    input_image = str(test_data_dir / 'water_mask_input.tif')
    output_image = str(tmp_path / 'water_mask_output.wgs84')
    validation_text = str(test_data_dir / 'water_mask_output_info.txt')
    water_mask.create_water_mask(input_image, output_image, gdal_format='ISCE', tmp_path=tmp_path)
    info_from_img = gdal.Info(output_image)
    info_from_txt = open(validation_text).read()
    assert info_from_img.split('\n')[4:] == info_from_txt.split('\n')[4:]
