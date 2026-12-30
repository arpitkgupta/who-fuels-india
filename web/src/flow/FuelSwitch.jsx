import './FuelSwitch.css';

const SHORT_NAMES = { crude_oil: 'Oil', lng: 'Gas', coking_coal: 'Coking coal', other_coal: 'Other coal' };

export default function FuelSwitch({ fuels, current, onChange }) {
  return (
    <div className="fuel-switch" role="group" aria-label="Fuel">
      {fuels.map(({ id }) => (
        <button key={id} type="button" aria-pressed={id === current} onClick={() => onChange(id)}>{SHORT_NAMES[id]}</button>
      ))}
    </div>
  );
}
