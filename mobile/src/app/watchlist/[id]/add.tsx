import { useLocalSearchParams } from 'expo-router';

import { AddAssetScreen } from '../../../features/watchlist/presentation/AddAssetScreen';

export default function AddAssetRoute() {
  const { id, saved = '' } = useLocalSearchParams<{ id: string; saved?: string }>();
  return <AddAssetScreen savedAssetKeys={saved.split(',')} watchlistId={Number(id)} />;
}
