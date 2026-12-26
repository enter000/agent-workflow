export function silence() {
  const turnDown = ({ target }) => {
    if (target.volume) target.volume = 0
  }
  for (const name of ['loadstart', 'play', 'volumechange']) document.addEventListener(name, turnDown, true)
}
