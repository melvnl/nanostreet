import { router, Stack } from 'expo-router';
import { useCallback, useState } from 'react';
import { FlatList, StyleSheet, View } from 'react-native';

import type { WatchlistItem } from '../business/models';
import { assetKey, inOrder, moveBy, sortByDailyChange, summarizeProblems } from '../business/watchlist';
import { getWatchlist, removeItem, reorderItems } from '../service/watchlistApi';
import { HttpError } from '../../../infrastructure/http/client';
import {
  type ActionFailure,
  Button,
  EmptyState,
  ErrorNotice,
  ErrorState,
  Loading,
  PinnedFailure,
  PillSwitch,
  WarningNotice,
} from './components';
import { ItemRow } from './ItemRow';
import { messageOf, useLoad } from './useLoad';

type ItemView = 'savedOrder' | 'dailyChange';

export function WatchlistDetailScreen({ watchlistId }: { watchlistId: number }) {
  const load = useCallback(() => getWatchlist(watchlistId), [watchlistId]);
  const { state, reload, retry, update } = useLoad(load);
  const [view, setView] = useState<ItemView>('savedOrder');
  /** Item ids in the order being edited, or null when the user is not reordering. */
  const [draftOrder, setDraftOrder] = useState<number[] | null>(null);
  const [saving, setSaving] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const [failure, setFailure] = useState<ActionFailure | null>(null);

  if (state.status === 'loading') {
    return <Loading label="Loading prices…" />;
  }
  if (state.status === 'failed') {
    return <ErrorState message={state.message} onRetry={retry} />;
  }

  const { items, name } = state.data;
  const problems = summarizeProblems(items);
  const shown = draftOrder
    ? inOrder(items, draftOrder)
    : view === 'dailyChange'
      ? sortByDailyChange(items)
      : items;

  const remove = async (item: WatchlistItem) => {
    setFailure(null);
    try {
      await removeItem(watchlistId, item.id);
      update((detail) => ({ ...detail, items: detail.items.filter(({ id }) => id !== item.id) }));
    } catch (error) {
      setFailure({ title: `Could not remove ${item.symbol}`, message: messageOf(error) });
      reload();
    }
  };

  const startReorder = () => {
    setView('savedOrder');
    setFailure(null);
    setDraftOrder(items.map((item) => item.id));
  };

  const saveOrder = async (ids: number[]) => {
    setSaving(true);
    setFailure(null);
    try {
      await reorderItems(watchlistId, ids);
      update((detail) => ({ ...detail, items: inOrder(detail.items, ids) }));
      setDraftOrder(null);
    } catch (error) {
      setFailure({ title: 'Could not save the order', message: messageOf(error) });
      // The list changed on another phone, so this draft can never be saved.
      if (error instanceof HttpError && error.code === 'order_mismatch') {
        setDraftOrder(null);
        await reload();
      }
    } finally {
      setSaving(false);
    }
  };

  const refresh = async () => {
    setFailure(null);
    setRefreshing(true);
    await reload();
    setRefreshing(false);
  };

  const rowActions = (item: WatchlistItem, index: number) =>
    draftOrder ? (
      <>
        <Button
          accessibilityLabel={`Move ${item.symbol} up`}
          disabled={saving || index === 0}
          kind="secondary"
          label="↑"
          onPress={() => setDraftOrder(moveBy(draftOrder, index, -1))}
        />
        <Button
          accessibilityLabel={`Move ${item.symbol} down`}
          disabled={saving || index === draftOrder.length - 1}
          kind="secondary"
          label="↓"
          onPress={() => setDraftOrder(moveBy(draftOrder, index, 1))}
        />
      </>
    ) : (
      <Button
        accessibilityLabel={`Remove ${item.symbol}`}
        kind="secondary"
        label="Remove"
        onPress={() => remove(item)}
      />
    );

  return (
    <>
      <Stack.Screen options={{ title: name }} />
      <PinnedFailure failure={failure} />
      <FlatList
        accessibilityLabel="Watchlist items"
        contentContainerStyle={styles.list}
        data={shown}
        keyExtractor={(item) => String(item.id)}
        onRefresh={draftOrder ? undefined : refresh}
        refreshing={refreshing}
        ListHeaderComponent={
          <View style={styles.header}>
            {draftOrder ? (
              <View style={styles.buttons}>
                <Button
                  disabled={saving}
                  label="Save order"
                  onPress={() => saveOrder(draftOrder)}
                />
                <Button
                  disabled={saving}
                  kind="secondary"
                  label="Cancel"
                  onPress={() => setDraftOrder(null)}
                />
              </View>
            ) : (
              <>
                <View style={styles.buttons}>
                  <Button
                    label="Add asset"
                    onPress={() =>
                      router.push({
                        pathname: '/watchlist/[id]/add',
                        params: { id: watchlistId, saved: items.map(assetKey).join(',') },
                      })
                    }
                  />
                  {items.length > 1 && (
                    <Button kind="secondary" label="Reorder" onPress={startReorder} />
                  )}
                </View>
                {items.length > 1 && (
                  <PillSwitch
                    onSelect={setView}
                    options={[
                      { value: 'savedOrder', label: 'My order' },
                      { value: 'dailyChange', label: 'Daily change' },
                    ]}
                    selected={view}
                  />
                )}
              </>
            )}
            {state.refreshError && (
              <ErrorNotice message={`These prices may be out of date. ${state.refreshError}`} />
            )}
            {problems.length > 0 && <WarningNotice lines={problems} title="Some data is missing" />}
          </View>
        }
        ListEmptyComponent={
          <EmptyState title="Nothing here yet" hint="Add a stock or a coin to follow its price." />
        }
        renderItem={({ item, index }) => (
          <ItemRow actions={rowActions(item, index)} item={item} />
        )}
      />
    </>
  );
}

const styles = StyleSheet.create({
  list: { flexGrow: 1, gap: 12, padding: 16 },
  header: { gap: 12 },
  buttons: { flexDirection: 'row', gap: 10 },
});
