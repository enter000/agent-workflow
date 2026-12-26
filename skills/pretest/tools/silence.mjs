const PLAYWRIGHT_DISABLED_FEATURES = [
  'AvoidUnnecessaryBeforeUnloadCheckSync',
  'BoundaryEventDispatchTracksNodeRemoval',
  'DestroyProfileOnBrowserClose',
  'DialMediaRouteProvider',
  'GlobalMediaControls',
  'HttpsUpgrades',
  'LensOverlay',
  'MediaRouter',
  'PaintHolding',
  'ThirdPartyStoragePartitioning',
  'Translate',
  'AutoDeElevate',
  'RenderDocument',
  'OptimizationHints',
]
const NOW_PLAYING_FEATURES = ['HardwareMediaKeyHandling', 'MediaSessionService']

export const QUIET_CHROMIUM = [
  '--mute-audio',
  '--disable-audio-output',
  `--disable-features=${[...PLAYWRIGHT_DISABLED_FEATURES, ...NOW_PLAYING_FEATURES].join(',')}`,
]

const MEDIA_FILE = /\.(mp4|m4v|mov|webm|m3u8|mp3|m4a|aac|wav|ogg)$/i

export const isMedia = (request) => request.resourceType() === 'media' || MEDIA_FILE.test(new URL(request.url()).pathname)

export function silence() {
  const isSafariEngine = navigator.vendor.startsWith('Apple')
  const { play } = HTMLMediaElement.prototype
  const turnDown = (media) => {
    if (media.volume) media.volume = 0
    if (isSafariEngine && !media.muted) media.muted = true
  }
  for (const name of ['loadstart', 'play', 'volumechange']) {
    document.addEventListener(name, ({ target }) => target instanceof HTMLMediaElement && turnDown(target), true)
  }
  HTMLMediaElement.prototype.play = function quietPlay() {
    turnDown(this)
    return play.call(this)
  }
}
