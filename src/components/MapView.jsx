import { MapContainer, Marker, Popup, TileLayer, Polyline } from "react-leaflet";
import L from "leaflet";

const icon = new L.Icon({
  iconUrl: "https://unpkg.com/leaflet@1.7.1/dist/images/marker-icon.png",
  iconRetinaUrl: "https://unpkg.com/leaflet@1.7.1/dist/images/marker-icon-2x.png",
  shadowUrl: "https://unpkg.com/leaflet@1.7.1/dist/images/marker-shadow.png",
  iconSize: [25, 41],
  iconAnchor: [12, 41],
  popupAnchor: [1, -34],
  shadowSize: [41, 41]
});

function decodePolyline(encoded) {
  if (typeof encoded !== "string" || !encoded) return [];
  const points = [];
  let index = 0;
  let latitude = 0;
  let longitude = 0;

  function readDelta() {
    let result = 0;
    let shift = 0;
    let byte;
    do {
      if (index >= encoded.length || shift > 30) return null;
      byte = encoded.charCodeAt(index++) - 63;
      if (byte < 0 || byte > 63) return null;
      result |= (byte & 0x1f) << shift;
      shift += 5;
    } while (byte >= 0x20);
    return result & 1 ? ~(result >> 1) : result >> 1;
  }

  while (index < encoded.length && points.length < 5000) {
    const latitudeDelta = readDelta();
    const longitudeDelta = readDelta();
    if (latitudeDelta === null || longitudeDelta === null) return [];
    latitude += latitudeDelta;
    longitude += longitudeDelta;
    const point = [latitude / 1e5, longitude / 1e5];
    if (point.every(Number.isFinite) && point[0] >= 6 && point[0] <= 38 && point[1] >= 68 && point[1] <= 98) {
      points.push(point);
    }
  }
  return points;
}

export default function MapView({ destinations = [], route = [], origin = null, routeEstimate = null }) {
  const roadPath = decodePolyline(routeEstimate?.encodedPolyline);
  const schematicPath = [
    ...(origin?.coordinates ? [origin.coordinates] : []),
    ...route.map((day) => day.coordinates).filter((coordinates) => Array.isArray(coordinates) && coordinates.length === 2)
  ];
  const path = roadPath.length > 1 ? roadPath : schematicPath;
  return (
    <MapContainer center={[22.5937, 78.9629]} zoom={5} scrollWheelZoom={false} style={{ height: "600px" }} className="map-frame rounded-3">
      <TileLayer attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors' url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />
      {origin?.coordinates && (
        <Marker position={origin.coordinates} icon={icon}>
          <Popup>
            <strong>Starting place</strong>
            <p className="mb-0">{origin.name}</p>
          </Popup>
        </Marker>
      )}
      {destinations.filter((destination) => destination.lat && destination.lng).map((destination) => (
        <Marker key={destination.id} position={[destination.lat, destination.lng]} icon={icon}>
          <Popup>
            <strong>{destination.name}</strong>
            <p className="mb-0">{destination.description}</p>
            <small className="text-secondary">Catalogue description not source-reviewed.</small>
          </Popup>
        </Marker>
      ))}
      {path.length > 1 && (
        <Polyline
          positions={path}
          pathOptions={{
            color: "#b89a60",
            weight: 4,
            opacity: 0.75,
            dashArray: roadPath.length > 1 ? undefined : "10, 10"
          }}
        />
      )}
    </MapContainer>
  );
}
