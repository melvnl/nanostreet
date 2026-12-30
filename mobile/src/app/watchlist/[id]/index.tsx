import { useLocalSearchParams } from 'expo-router';

import { WatchlistDetailScreen } from '../../../features/watchlist/presentation/WatchlistDetailScreen';

export default function WatchlistRoute() {
  const { id } = useLocalSearchParams<{ id: string }>();
  return <WatchlistDetailScreen watchlistId={Number(id)} />;
}
