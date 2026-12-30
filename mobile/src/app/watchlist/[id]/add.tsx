import { useLocalSearchParams } from 'expo-router';

import { AddAssetScreen } from '../../../features/watchlist/presentation/AddAssetScreen';

export default function AddAssetRoute() {
  const { id } = useLocalSearchParams<{ id: string }>();
  return <AddAssetScreen watchlistId={Number(id)} />;
}
