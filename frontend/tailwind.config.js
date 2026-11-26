/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        canvas: '#F8F8FB',
        ink: '#171D38',
        primary: {
          50: '#F2EFFE',
          100: '#E7E0FD',
          200: '#D1C3FB',
          300: '#B49BF8',
          400: '#8E6EF5',
          500: '#6E4BF1',
          600: '#5F3BEF',
          700: '#4C2CD6',
          800: '#3E25AE',
          900: '#342089',
        },
        violetaccent: '#8E6EF5',
      },
      fontFamily: {
        sans: ['Inter', 'Plus Jakarta Sans', 'ui-sans-serif', 'system-ui', 'sans-serif'],
      },
      boxShadow: {
        card: '0 4px 24px -8px rgba(23, 29, 56, 0.10)',
        soft: '0 10px 40px -12px rgba(23, 29, 56, 0.14)',
        glow: '0 12px 32px -10px rgba(110, 75, 241, 0.55)',
      },
      borderRadius: {
        '2xl': '1.15rem',
        '3xl': '1.6rem',
      },
      keyframes: {
        fadeUp: {
          '0%': { opacity: '0', transform: 'translateY(10px)' },
          '100%': { opacity: '1', transform: 'translateY(0)' },
        },
        shimmer: {
          '100%': { transform: 'translateX(100%)' },
        },
      },
      animation: {
        fadeUp: 'fadeUp .45s ease-out both',
        shimmer: 'shimmer 1.6s infinite',
      },
    },
  },
  plugins: [],
}
