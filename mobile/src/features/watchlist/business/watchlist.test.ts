import { moveItem } from './watchlist';

test('a dragged item lands where it was dropped, in both directions, and nothing is lost', () => {
  const list = ['a', 'b', 'c', 'd'];

  expect(moveItem(list, 0, 2)).toEqual(['b', 'c', 'a', 'd']);
  expect(moveItem(list, 3, 0)).toEqual(['d', 'a', 'b', 'c']);
  expect(moveItem(list, 1, 1)).toEqual(list);
  expect(list).toEqual(['a', 'b', 'c', 'd']);
});
