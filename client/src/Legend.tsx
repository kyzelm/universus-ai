import {keyName, options, type Bindings} from './options'

/** Both seats' keys for one thing, 1P's first: "U/Num7". */
function keys(f: (b: Bindings) => string[]) {
  return options.keys.map((b) => f(b).map(keyName).join('')).join('/')
}

/** The keys a menu takes, from the seats' bindings, along the bottom edge: the screen is played by them alone. */
export default function Legend({move = 'move', select = 'select', back}: {move?: string; select?: string; back?: string}) {
  return (
    <p className="legend">
      <span>
        {keys((b) => [b.up, b.down, b.left, b.right])} {move}
      </span>
      <span>
        {keys((b) => [b.lp])} {select}
        {back && ` · ${keys((b) => [b.lk])} ${back}`}
      </span>
    </p>
  )
}
