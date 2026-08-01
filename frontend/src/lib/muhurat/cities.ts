import type { City } from "./types";

/** Preset Indian cities (default: Mumbai — home of NSE). */
export const CITIES: City[] = [
  { id: "mumbai", name: "Mumbai", lat: 19.076, lng: 72.8777 },
  { id: "delhi", name: "Delhi", lat: 28.6139, lng: 77.209 },
  { id: "kolkata", name: "Kolkata", lat: 22.5726, lng: 88.3639 },
  { id: "chennai", name: "Chennai", lat: 13.0827, lng: 80.2707 },
  { id: "bengaluru", name: "Bengaluru", lat: 12.9716, lng: 77.5946 },
  { id: "hyderabad", name: "Hyderabad", lat: 17.385, lng: 78.4867 },
  { id: "ahmedabad", name: "Ahmedabad", lat: 23.0225, lng: 72.5714 },
  { id: "pune", name: "Pune", lat: 18.5204, lng: 73.8567 },
  { id: "jaipur", name: "Jaipur", lat: 26.9124, lng: 75.7873 },
  { id: "lucknow", name: "Lucknow", lat: 26.8467, lng: 80.9462 },
];

export const DEFAULT_CITY = CITIES[0];

export function cityById(id: string | null | undefined): City {
  return CITIES.find((c) => c.id === id) ?? DEFAULT_CITY;
}
