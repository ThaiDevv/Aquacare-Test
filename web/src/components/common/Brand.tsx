/** Giọt nước ôm một con cá: nước và cá là hai thứ AquaCare trông nom. */
export default function Brand() {
  return <>
    <svg width="30" height="34" viewBox="0 0 30 34" aria-hidden="true">
      <path fill="currentColor" d="M15 0C12 6 1 13.5 1 20a14 14 0 0 0 28 0C29 13.5 18 6 15 0Z"/>
      <path fill="var(--brand-fish, #fff)" d="M25 20.5C22 16.5 15.5 15.5 11 19L5.5 15.5C7 18.7 7 22.3 5.5 25.5L11 22C15.5 25.5 22 24.5 25 20.5Z"/>
      <circle cx="20.5" cy="19.5" r="1.2" fill="currentColor"/>
    </svg>
    AquaCare
  </>;
}
