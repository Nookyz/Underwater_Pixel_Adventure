class_name ItemView
extends Control
## Base of everything that shows an item large. Clicks inside it do not close the viewer.

## The item has turned into another one, which should be shown instead.
signal replaced(new_item: ItemData)

## Set before the view enters the tree.
var item: ItemData
