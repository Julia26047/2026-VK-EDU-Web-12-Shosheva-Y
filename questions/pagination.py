from django.core.paginator import Paginator, PageNotAnInteger, EmptyPage


def get_visible_pages(current, total, around=2):
    if total <= 7:
        return list(range(1, total + 1))

    pages = {1, total}
    for delta in range(1, around + 1):
        if current - delta >= 1:
            pages.add(current - delta)
        if current + delta <= total:
            pages.add(current + delta)

    sorted_pages = sorted(pages)
    result = []
    prev = 0
    for p in sorted_pages:
        if p - prev > 1:
            result.append(None)
        result.append(p)
        prev = p
    return result


def paginate(queryset, request, per_page=10):
    paginator = Paginator(queryset, per_page)
    page_number = request.GET.get('page', 1)
    try:
        page_obj = paginator.page(page_number)
    except PageNotAnInteger:
        page_obj = paginator.page(1)
    except EmptyPage:
        page_obj = paginator.page(paginator.num_pages)

    page_obj.visible_pages = get_visible_pages(page_obj.number, paginator.num_pages)
    return page_obj
