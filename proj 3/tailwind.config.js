/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        ink: {
          black: '#1A1A1A',
          deep: '#333333',
          paper: '#F5F5F5',
          tile: '#4A5A6A',
          water: '#5B89A6',
          cinnabar: '#C83C23',
        },
      },
      boxShadow: {
        panel: '0 10px 30px rgba(26, 26, 26, 0.12)',
      },
    },
  },
  plugins: [],
}
