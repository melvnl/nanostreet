import { router } from 'expo-router';
import { useState } from 'react';
import { Alert, FlatList, Pressable, StyleSheet, Text, TextInput, View } from 'react-native';

import type { WatchlistSummary } from '../business/models';
import { createWatchlist, deleteWatchlist, listWatchlists } from '../service/watchlistApi';
import {
  type ActionFailure,
  Button,
  EmptyState,
  ErrorNotice,
  ErrorState,
  Loading,
  PinnedFailure,
} from './components';
import { colors } from './theme';
import { messageOf, useLoad } from './useLoad';

export function WatchlistListScreen() {
  const { state, reload, retry, update } = useLoad(listWatchlists);
  const [name, setName] = useState('');
  const [saving, setSaving] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const [failure, setFailure] = useState<ActionFailure | null>(null);

  if (state.status === 'loading') {
    return <Loading label="Loading your watchlists…" />;
  }
  if (state.status === 'failed') {
    return <ErrorState message={state.message} onRetry={retry} />;
  }

  const create = async () => {
    setSaving(true);
    setFailure(null);
    try {
      const created = await createWatchlist(name.trim());
      update((watchlists) => [...watchlists, created]);
      setName('');
    } catch (error) {
      setFailure({ title: 'Could not create the watchlist', message: messageOf(error) });
    } finally {
      setSaving(false);
    }
  };

  const remove = async ({ id, name }: WatchlistSummary) => {
    setFailure(null);
    try {
      await deleteWatchlist(id);
      update((watchlists) => watchlists.filter((watchlist) => watchlist.id !== id));
    } catch (error) {
      setFailure({ title: `Could not delete ${name}`, message: messageOf(error) });
      reload();
    }
  };

  const confirmRemove = (watchlist: WatchlistSummary) =>
    Alert.alert(`Delete “${watchlist.name}”?`, 'Its saved items will be removed too.', [
      { text: 'Cancel', style: 'cancel' },
      { text: 'Delete', style: 'destructive', onPress: () => remove(watchlist) },
    ]);

  const refresh = async () => {
    setFailure(null);
    setRefreshing(true);
    await reload();
    setRefreshing(false);
  };

  return (
    <>
      <PinnedFailure failure={failure} />
      <FlatList
        contentContainerStyle={styles.list}
        data={state.data}
        keyExtractor={(watchlist) => String(watchlist.id)}
        keyboardShouldPersistTaps="handled"
        onRefresh={refresh}
        refreshing={refreshing}
        ListHeaderComponent={
          <View style={styles.header}>
            <View style={styles.create}>
              <TextInput
                accessibilityLabel="New watchlist name"
                maxLength={100}
                onChangeText={setName}
                placeholder="New watchlist name"
                placeholderTextColor={colors.secondaryText}
                style={styles.input}
                value={name}
              />
              <Button disabled={saving || name.trim() === ''} label="Create" onPress={create} />
            </View>
            {state.refreshError && (
              <ErrorNotice message={`This list may be out of date. ${state.refreshError}`} />
            )}
          </View>
        }
        ListEmptyComponent={
          <EmptyState title="No watchlists yet" hint="Name your first one above to get started." />
        }
        renderItem={({ item }) => (
          <View style={styles.card}>
            <Pressable
              accessibilityLabel={`Open ${item.name}`}
              accessibilityRole="button"
              onPress={() => router.push(`/watchlist/${item.id}`)}
              style={styles.open}
            >
              <Text style={styles.name}>{item.name}</Text>
              <Text style={styles.count}>
                {item.itemCount === 1 ? '1 item' : `${item.itemCount} items`}
              </Text>
            </Pressable>
            <Button
              accessibilityLabel={`Delete ${item.name}`}
              kind="secondary"
              label="Delete"
              onPress={() => confirmRemove(item)}
            />
          </View>
        )}
      />
    </>
  );
}

const styles = StyleSheet.create({
  list: { flexGrow: 1, gap: 12, padding: 16 },
  header: { gap: 12 },
  create: { flexDirection: 'row', gap: 10 },
  input: {
    backgroundColor: colors.control,
    borderColor: colors.border,
    borderRadius: 24,
    borderWidth: 1,
    color: colors.text,
    flex: 1,
    fontSize: 16,
    minHeight: 44,
    paddingHorizontal: 16,
  },
  card: {
    alignItems: 'center',
    backgroundColor: colors.card,
    borderRadius: 18,
    flexDirection: 'row',
    gap: 12,
    padding: 16,
  },
  open: { flex: 1, gap: 4 },
  name: { color: colors.text, fontSize: 18, fontWeight: '600' },
  count: { color: colors.secondaryText, fontSize: 14 },
});
