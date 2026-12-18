type IconProps = { size?: number };

const base = (size: number) => ({
  width: size,
  height: size,
  viewBox: '0 0 24 24',
  fill: 'none',
  stroke: 'currentColor',
  strokeWidth: 1.7,
  strokeLinecap: 'round' as const,
  strokeLinejoin: 'round' as const,
  'aria-hidden': true,
});

export const CartIcon = ({ size = 18 }: IconProps) => (
  <svg {...base(size)}>
    <circle cx="9.5" cy="20" r="1.3" />
    <circle cx="17.5" cy="20" r="1.3" />
    <path d="M2.8 3.5h2.3l2.4 11h10.9l2.1-8H6.2" />
  </svg>
);

export const SearchIcon = ({ size = 16 }: IconProps) => (
  <svg {...base(size)}>
    <circle cx="11" cy="11" r="6.4" />
    <path d="M16 16l4.2 4.2" />
  </svg>
);

export const HomeIcon = ({ size = 19 }: IconProps) => (
  <svg {...base(size)}>
    <path d="M4 10.6 12 4l8 6.6V20H4z" />
  </svg>
);

export const StoreIcon = ({ size = 19 }: IconProps) => (
  <svg {...base(size)}>
    <path d="M3.2 9.2 4.8 4.6h14.4l1.6 4.6" />
    <path d="M4.6 9.2V20h14.8V9.2" />
    <path d="M9.4 20v-5.4h5.2V20" />
  </svg>
);

export const BagIcon = ({ size = 19 }: IconProps) => (
  <svg {...base(size)}>
    <path d="M5.5 8h13l1 12h-15z" />
    <path d="M9 8V6.2a3 3 0 0 1 6 0V8" />
  </svg>
);

export const GridIcon = ({ size = 19 }: IconProps) => (
  <svg {...base(size)}>
    <rect x="4" y="4" width="7" height="7" rx="1.6" />
    <rect x="13" y="4" width="7" height="7" rx="1.6" />
    <rect x="4" y="13" width="7" height="7" rx="1.6" />
    <rect x="13" y="13" width="7" height="7" rx="1.6" />
  </svg>
);

export const UserIcon = ({ size = 19 }: IconProps) => (
  <svg {...base(size)}>
    <circle cx="12" cy="8.4" r="3.5" />
    <path d="M5.2 20c1.6-3.3 3.9-4.9 6.8-4.9s5.2 1.6 6.8 4.9" />
  </svg>
);

export const BackIcon = ({ size = 17 }: IconProps) => (
  <svg {...base(size)}>
    <path d="M5 12h13M12 6l6 6-6 6" />
  </svg>
);

export const CheckIcon = ({ size = 14 }: IconProps) => (
  <svg {...base(size)}>
    <path d="M4.5 12.5l5 5 10-11" />
  </svg>
);
