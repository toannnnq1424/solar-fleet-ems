import { l } from './i18n.js';
import { icon } from './icons.js';

// User-provided illustrations, not photographs of the customer's property.
// Match declared installation type only; never infer it from a name or capacity.
export const plantIllustrations = {
  RESIDENTIAL: {file:'plant_residential.jpg', label:()=>l('Nhà ở','Residential')},
  ROOFTOP_CI: {file:'plant_commercial.jpg', label:()=>l('Mái nhà xưởng / thương mại','Commercial rooftop')},
  GROUND_MOUNT: {file:'plant_utility.jpg', label:()=>l('Trang trại điện mặt trời','Ground-mounted solar')},
};

const detailImages = {
  RESIDENTIAL: 'plant_residential_detail.webp',
  ROOFTOP_CI: 'plant_commercial_detail.webp',
  GROUND_MOUNT: 'plant_ground_detail.webp',
};

export function plantMedia(ui, site, compact = false, {variant} = {}) {
  const kind = String(site.declared_specs?.plant_type || site.plant_type || '').toUpperCase();
  const asset = plantIllustrations[kind];
  const thumbnail = variant === 'fleet';
  if (!asset && !variant) return ui.div(compact ? 'site-emblem' : 'plant-media-placeholder', icon('plant'),
    compact ? null : ui.e('span',l('Chưa có ảnh công trình','No plant photograph')));
  const figure = ui.e('figure','',thumbnail ? 'plant-media compact fleet-plant-thumbnail' :
    compact ? 'plant-media compact' : 'plant-media');
  const img = ui.e('img');
  const filename = thumbnail ? asset?.file.replace('.jpg', '_thumb.webp') || 'plant_overview_thumb.webp'
    : variant === 'detail' ? detailImages[kind] || 'plant_overview_detail.webp' : asset.file;
  img.src = '/static/img/' + filename;
  img.alt = (asset?.label() || l('Hệ thống điện mặt trời', 'Solar PV installation')) +
    ' · ' + l('ảnh minh họa','illustration');
  img.loading = thumbnail || variant === 'detail' ? 'lazy' : 'eager';
  img.decoding = 'async';
  img.width = thumbnail ? 288 : variant === 'detail' ? 1040 : 1376;
  img.height = thumbnail ? 160 : variant === 'detail' ? 585 : 768;
  figure.append(img);
  if (!thumbnail) figure.append(ui.e('figcaption',l('Ảnh minh họa','Illustration')));
  return figure;
}
