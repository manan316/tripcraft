import { render, screen, fireEvent } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import PreferenceChips from './PreferenceChips';
import { PREFERENCE_OPTIONS } from '../types';

describe('PreferenceChips', () => {
  it('renders all preference options', () => {
    render(<PreferenceChips selected={[]} onChange={() => {}} />);
    PREFERENCE_OPTIONS.forEach((pref) => {
      expect(screen.getByRole('button', { name: new RegExp(pref) })).toBeInTheDocument();
    });
  });

  it('marks selected preferences with aria-pressed="true"', () => {
    const selected = ['Sightseeing', 'Culture'] as any;
    render(<PreferenceChips selected={selected} onChange={() => {}} />);
    
    expect(screen.getByRole('button', { name: /Sightseeing/ })).toHaveAttribute('aria-pressed', 'true');
    expect(screen.getByRole('button', { name: /Culture/ })).toHaveAttribute('aria-pressed', 'true');
    expect(screen.getByRole('button', { name: /Nature/ })).toHaveAttribute('aria-pressed', 'false');
  });

  it('calls onChange with new selection when clicking an unselected chip', () => {
    const handleChange = vi.fn();
    render(<PreferenceChips selected={['Sightseeing'] as any} onChange={handleChange} />);
    
    fireEvent.click(screen.getByRole('button', { name: /Nature/ }));
    expect(handleChange).toHaveBeenCalledWith(['Sightseeing', 'Nature']);
  });

  it('calls onChange removing selection when clicking a selected chip', () => {
    const handleChange = vi.fn();
    render(<PreferenceChips selected={['Sightseeing', 'Nature'] as any} onChange={handleChange} />);
    
    fireEvent.click(screen.getByRole('button', { name: /Nature/ }));
    expect(handleChange).toHaveBeenCalledWith(['Sightseeing']);
  });
});
