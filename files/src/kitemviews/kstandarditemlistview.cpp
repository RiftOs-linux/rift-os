/*
 * SPDX-FileCopyrightText: 2012 Peter Penz <peter.penz19@gmail.com>
 *
 * SPDX-License-Identifier: GPL-2.0-or-later
 */

#include <QApplication>

#include "kstandarditemlistview.h"

#include "kstandarditemlistwidget.h"
#include "ui/tokens.h" // Rift

#include <KIconLoader>

KStandardItemListView::KStandardItemListView(QGraphicsWidget *parent)
    : KItemListView(parent)
    , m_itemLayout(DetailsLayout)
{
    setAcceptDrops(true);
    setScrollOrientation(Qt::Vertical);
    setVisibleRoles({"text"});
    // Rift: no stripes; Windows shows rows on one surface (explorer spec 1.5).
    setAlternateBackgrounds(false);
}

KStandardItemListView::~KStandardItemListView()
{
}

void KStandardItemListView::setItemLayout(ItemLayout layout)
{
    if (m_itemLayout == layout) {
        return;
    }

    beginTransaction();

    const ItemLayout previous = m_itemLayout;
    m_itemLayout = layout;

    // keep the leading padding option unchanged here
    setHighlightEntireRow(itemLayoutHighlightEntireRow(layout));
    setSupportsItemExpanding(itemLayoutSupportsItemExpanding(layout));
    // Rift: Small icons flow in rows; List keeps Dolphin's columns.
    setScrollOrientation(layout == CompactLayout && !m_riftFlowRows ? Qt::Horizontal : Qt::Vertical);

    onItemLayoutChanged(layout, previous);

    endTransaction();
}

KStandardItemListView::ItemLayout KStandardItemListView::itemLayout() const
{
    return m_itemLayout;
}

void KStandardItemListView::setRiftMetrics(int rowHeight, int cellWidth, bool flowRows)
{
    if (rowHeight == m_riftRowHeight && cellWidth == m_riftCellWidth && flowRows == m_riftFlowRows) {
        return;
    }
    beginTransaction();
    m_riftRowHeight = qMax(0, rowHeight);
    m_riftCellWidth = qMax(0, cellWidth);
    m_riftFlowRows = flowRows;
    setScrollOrientation(m_itemLayout == CompactLayout && !m_riftFlowRows ? Qt::Horizontal : Qt::Vertical);
    reapplyItemSize();
    endTransaction();
}

int KStandardItemListView::riftRowHeight() const
{
    return m_riftRowHeight;
}

int KStandardItemListView::riftCellWidth() const
{
    return m_riftCellWidth;
}

bool KStandardItemListView::riftFlowRows() const
{
    return m_riftFlowRows;
}

QSizeF KStandardItemListView::adjustedItemSize(const QSizeF &requested) const
{
    QSizeF size = requested;
    if (m_riftRowHeight > 0 && (m_itemLayout == DetailsLayout || m_itemLayout == CompactLayout) && size.height() > 0) {
        size.setHeight(qMax<qreal>(size.height(), m_riftRowHeight));
    }
    if (m_riftCellWidth > 0 && m_itemLayout != DetailsLayout && size.width() > 0) {
        size.setWidth(m_riftCellWidth);
    }
    return size;
}

KItemListWidgetCreatorBase *KStandardItemListView::defaultWidgetCreator() const
{
    return new KItemListWidgetCreator<KStandardItemListWidget>();
}

KItemListGroupHeaderCreatorBase *KStandardItemListView::defaultGroupHeaderCreator() const
{
    return new KItemListGroupHeaderCreator<KStandardItemListGroupHeader>();
}

void KStandardItemListView::initializeItemListWidget(KItemListWidget *item)
{
    KStandardItemListWidget *standardItemListWidget = qobject_cast<KStandardItemListWidget *>(item);
    Q_ASSERT(standardItemListWidget);

    switch (itemLayout()) {
    case IconsLayout:
        standardItemListWidget->setLayout(KStandardItemListWidget::IconsLayout);
        break;
    case CompactLayout:
        standardItemListWidget->setLayout(KStandardItemListWidget::CompactLayout);
        break;
    case DetailsLayout:
        standardItemListWidget->setLayout(KStandardItemListWidget::DetailsLayout);
        break;
    default:
        Q_ASSERT(false);
        break;
    }

    standardItemListWidget->setHighlightEntireRow(highlightEntireRow());
    standardItemListWidget->setSupportsItemExpanding(supportsItemExpanding());
}

bool KStandardItemListView::itemSizeHintUpdateRequired(const QSet<QByteArray> &changedRoles) const
{
    // The only thing that can modify the item's size hint is the amount of space
    // needed to display the text for the visible roles.
    // Even if the icons have a different size they are always aligned within
    // the area defined by KItemStyleOption.iconSize and hence result in no
    // change of the item-size.
    const auto roles = visibleRoles();
    for (const QByteArray &role : roles) {
        if (changedRoles.contains(role)) {
            return true;
        }
    }
    return false;
}

bool KStandardItemListView::itemLayoutHighlightEntireRow(ItemLayout layout) const
{
    return layout == DetailsLayout;
}

bool KStandardItemListView::itemLayoutSupportsItemExpanding(ItemLayout layout) const
{
    return layout == DetailsLayout;
}

qreal KStandardItemListView::scrollSingleStep() const
{
    // Rift: one notch is the Windows step, about 100 px at 3 lines, whatever
    // the font. Details moves by the number of whole rows closest to it.
    const int lines = qMax(1, QApplication::wheelScrollLines());
    const qreal rowHeight = m_riftRowHeight > 0 ? m_riftRowHeight : itemSize().height();
    if (itemLayout() == DetailsLayout && rowHeight > 0) {
        const int rows = qMax(1, qRound(qreal(lines * Rift::Ui::Metrics::wheelLine) / rowHeight));
        return rows * rowHeight / lines;
    }
    return Rift::Ui::Metrics::wheelLine;
}

void KStandardItemListView::onItemLayoutChanged(ItemLayout current, ItemLayout previous)
{
    Q_UNUSED(current)
    Q_UNUSED(previous)
    updateLayoutOfVisibleItems();
}

void KStandardItemListView::onScrollOrientationChanged(Qt::Orientation current, Qt::Orientation previous)
{
    Q_UNUSED(current)
    Q_UNUSED(previous)
    updateLayoutOfVisibleItems();
}

void KStandardItemListView::onSupportsItemExpandingChanged(bool supportsExpanding)
{
    Q_UNUSED(supportsExpanding)
    updateLayoutOfVisibleItems();
}

void KStandardItemListView::polishEvent()
{
    switch (m_itemLayout) {
    case IconsLayout:
        applyDefaultStyleOption(style()->pixelMetric(QStyle::PM_LargeIconSize), 2, 4, 8);
        break;
    case CompactLayout:
        applyDefaultStyleOption(style()->pixelMetric(QStyle::PM_SmallIconSize), 2, 8, 0);
        break;
    case DetailsLayout:
        applyDefaultStyleOption(style()->pixelMetric(QStyle::PM_SmallIconSize), 2, 0, 0);
        break;
    default:
        Q_ASSERT(false);
        break;
    }

    QGraphicsWidget::polishEvent();
}

void KStandardItemListView::applyDefaultStyleOption(int iconSize, int padding, int horizontalMargin, int verticalMargin)
{
    KItemListStyleOption option = styleOption();

    if (option.iconSize < 0) {
        option.iconSize = iconSize;
    }
    if (option.padding < 0) {
        option.padding = padding;
    }
    if (option.horizontalMargin < 0) {
        option.horizontalMargin = horizontalMargin;
    }
    if (option.verticalMargin < 0) {
        option.verticalMargin = verticalMargin;
    }

    setStyleOption(option);
}

void KStandardItemListView::updateLayoutOfVisibleItems()
{
    if (model()) {
        const auto widgets = visibleItemListWidgets();
        for (KItemListWidget *widget : widgets) {
            initializeItemListWidget(widget);
        }
    }
}

#include "moc_kstandarditemlistview.cpp"
