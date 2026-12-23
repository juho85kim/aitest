"""회원가 계산의 단일 출처: 할인율 읽기와 단가 계산은 이 파일에만 둔다.

템플릿에서는 이렇게 쓴다.

    {% load member %}
    {{ product.price|member_price:member_tier|won }}
    {% member_rate member_tier %}

뷰는 member_unit_price를 불러 쓴다(상세 · 장바구니 · 주문).
"""

from django import template
from django.conf import settings

register = template.Library()


def discount_rate(tier):
    """회원 등급의 할인율(%). 운영 설정에서만 읽는다."""
    return settings.MEMBER_DISCOUNT_RATES[tier]


def member_unit_price(price, tier):
    """정가와 회원 등급으로 화면에 보일 단가(원). 할인율이 0이면 정가 그대로, 아니면 10원 미만을 버린다."""
    rate = discount_rate(tier)
    if rate == 0:
        return price
    discounted = price * (100 - rate) // 100
    return discounted - discounted % 10  # 10원 미만 버림


@register.filter
def member_price(price, tier):
    """목록에 보일 회원가(원)."""
    return member_unit_price(price, tier)


@register.simple_tag
def member_rate(tier):
    """헤더 배너에 적을 할인율(%)."""
    return discount_rate(tier)
