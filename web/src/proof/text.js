// Figures and dates as the proof parts write them.
const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
const FUEL = { crude_oil: 'crude oil', lng: 'LNG', coking_coal: 'coking coal', other_coal: 'other coal' };

export const fuelInText = (id) => FUEL[id];
export const millions = (tonnes) => (Math.abs(tonnes) / 1e6).toFixed(1);
export const atStart = (text) => text[0].toUpperCase() + text.slice(1);

/** "2025-11" -> "November 2025" */
export function monthInText(month) {
  const [year, number] = month.split('-');
  return `${MONTHS[number - 1]} ${year}`;
}

export const periodInText = ({ from, to }) => `${monthInText(from)} to ${monthInText(to)}`;
