from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import authenticate
from django.shortcuts import get_object_or_404
from .models import Permission, User, Tenant, Product, Customer, Order
from .serializers import (
    UserRegistrationSerializer, TenantSerializer, ProductSerializer,
    CustomerSerializer, OrderSerializer, OrderCreateSerializer
)



def check_user_permission(user_type, menu_name, action_name):
    try:
        permission_exists = Permission.objects.filter(
            user_type=user_type,
            menu_page__menu_name=menu_name,
            action__action_name=action_name,
            allowed=True
        ).exists()
        return permission_exists
    except Exception as e:
        print(f"Error checking permission: {e}")
        return False


def getUserDataLogin(user_id):
    user_detail = User.objects.filter(id=user_id).values(
        'id', 'email', 'name', 'is_superuser',
        'is_active','role'
    ).first()

    if not user_detail:
        return None
    
    permissions_query = Permission.objects.filter(
        role_id=user_detail['role'],
        allowed=True
    ).select_related('menu_page', 'action').values(
        'menu_page__menu_name', 'action__action_name'
    )

    permissions = {}
    for perm in permissions_query:
        menu_name = perm['menu_page__menu_name']
        action_name = perm['action__action_name']

        if menu_name not in permissions:
            permissions[menu_name] = []
        permissions[menu_name].append(action_name)

    data = {
        'user_detail': user_detail,
        'permission': permissions
    }
    return data


class RegisterView(APIView):
    permission_classes = [AllowAny]
    
    def post(self, request):
        serializer = UserRegistrationSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            refresh = RefreshToken.for_user(user)
            refresh['tenant_id'] = user.tenant_id
            refresh['role'] = user.role.role_name if user.role else None
            
            return Response({
                'message': 'Registration successful',
                'tokens': {
                    'refresh': str(refresh),
                    'access': str(refresh.access_token),
                }
            }, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class LoginView(APIView):
    permission_classes = [AllowAny]
    
    def post(self, request):
        email = request.data.get('email')
        password = request.data.get('password')
        
        user = authenticate(email=email, password=password)
        if not user:
            return Response({'error': 'Invalid credentials'}, status=status.HTTP_401_UNAUTHORIZED)
        
        if not user.is_active:
            return Response({'error': 'Account disabled'}, status=status.HTTP_403_FORBIDDEN)
        
        # Get user data with permissions
        user_data = getUserDataLogin(user.id)
        
        # Generate tokens
        refresh = RefreshToken.for_user(user)
        refresh['tenant_id'] = user.tenant_id
        refresh['role'] = user.role.role_name if user.role else None
        
        return Response({
            'message': 'Login successful',
            'user': user_data['user_detail'],
            'permissions': user_data['permission'],
            'tokens': {
                'refresh': str(refresh),
                'access': str(refresh.access_token),
            }
        }, status=status.HTTP_200_OK)



class TenantListCreateView(APIView):
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        if request.user.is_superuser:
            tenants = Tenant.objects.all()
        else:
            tenants = Tenant.objects.filter(id=request.user.tenant_id)
        
        serializer = TenantSerializer(tenants, many=True)
        return Response(serializer.data)
    
    def post(self, request):
        serializer = TenantSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class TenantDetailView(APIView):
    permission_classes = [IsAuthenticated]
    
    def get(self, request, pk):
        tenant = get_object_or_404(Tenant, pk=pk)
        if not request.user.is_superuser and tenant.id != request.user.tenant_id:
            return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)
        
        serializer = TenantSerializer(tenant)
        return Response(serializer.data)
    
    def put(self, request, pk):
        tenant = get_object_or_404(Tenant, pk=pk)
        if not request.user.is_superuser and tenant.id != request.user.tenant_id:
            return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)
        
        serializer = TenantSerializer(tenant, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    def delete(self, request, pk):
        if not request.user.is_superuser:
            return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)
        
        tenant = get_object_or_404(Tenant, pk=pk)
        tenant.delete()
        return Response({'message': 'Tenant deleted'}, status=status.HTTP_204_NO_CONTENT)


class ProductListCreateView(APIView):
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        role_name = request.user.role.role_name if request.user.role else None
        
        if role_name == 'store_owner':
            products = Product.objects.filter(tenant=request.user.tenant)
        elif role_name == 'staff':
            products = Product.objects.filter(tenant=request.user.tenant, assigned_staff=request.user)
        elif role_name == 'customer':
            products = Product.objects.filter(tenant=request.user.tenant, is_active=True)
        else:
            products = Product.objects.none()
        
        serializer = ProductSerializer(products, many=True)
        return Response(serializer.data)
    
    def post(self, request):
        role_name = request.user.role.role_name if request.user.role else None
        if role_name not in ['store_owner', 'staff']:
            return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)
        
        serializer = ProductSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save(tenant=request.user.tenant)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class ProductDetailView(APIView):
    permission_classes = [IsAuthenticated]
    
    def get(self, request, pk):
        product = get_object_or_404(Product, pk=pk, tenant=request.user.tenant)
        serializer = ProductSerializer(product)
        return Response(serializer.data)
    
    def put(self, request, pk):
        role_name = request.user.role.role_name if request.user.role else None
        if role_name not in ['store_owner', 'staff']:
            return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)
        
        product = get_object_or_404(Product, pk=pk, tenant=request.user.tenant)
        
        if role_name == 'staff' and request.user not in product.assigned_staff.all():
            return Response({'error': 'Not assigned to this product'}, status=status.HTTP_403_FORBIDDEN)
        
        serializer = ProductSerializer(product, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    def delete(self, request, pk):
        if request.user.role.role_name != 'store_owner':
            return Response({'error': 'Only store owners can delete'}, status=status.HTTP_403_FORBIDDEN)
        
        product = get_object_or_404(Product, pk=pk, tenant=request.user.tenant)
        product.delete()
        return Response({'message': 'Product deleted'}, status=status.HTTP_204_NO_CONTENT)

class CustomerListCreateView(APIView):
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        role_name = request.user.role.role_name if request.user.role else None
        
        if role_name in ['store_owner', 'staff']:
            customers = Customer.objects.filter(tenant=request.user.tenant)
        elif role_name == 'customer':
            customers = Customer.objects.filter(user=request.user)
        else:
            customers = Customer.objects.none()
        
        serializer = CustomerSerializer(customers, many=True)
        return Response(serializer.data)
    
    def post(self, request):
        serializer = CustomerSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class CustomerDetailView(APIView):
    permission_classes = [IsAuthenticated]
    
    def get(self, request, pk):
        customer = get_object_or_404(Customer, pk=pk)
        role_name = request.user.role.role_name if request.user.role else None
        
        if role_name in ['store_owner', 'staff']:
            if customer.tenant != request.user.tenant:
                return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)
        elif role_name == 'customer':
            if customer.user != request.user:
                return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)
        
        serializer = CustomerSerializer(customer)
        return Response(serializer.data)
    
    def put(self, request, pk):
        customer = get_object_or_404(Customer, pk=pk)
        
        if request.user.role.role_name == 'customer' and customer.user != request.user:
            return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)
        
        serializer = CustomerSerializer(customer, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class OrderListCreateView(APIView):
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        role_name = request.user.role.role_name if request.user.role else None
        
        if role_name == 'store_owner':
            orders = Order.objects.filter(tenant=request.user.tenant).select_related(
                'customer__user', 'assigned_staff'
            ).prefetch_related('items__product')
        elif role_name == 'staff':
            orders = Order.objects.filter(
                tenant=request.user.tenant, 
                assigned_staff=request.user
            ).select_related('customer__user').prefetch_related('items__product')
        elif role_name == 'customer':
            orders = Order.objects.filter(
                customer__user=request.user
            ).select_related('assigned_staff').prefetch_related('items__product')
        else:
            orders = Order.objects.none()
        
        serializer = OrderSerializer(orders, many=True)
        return Response(serializer.data)
    
    def post(self, request):
        if request.user.role.role_name != 'customer':
            return Response({'error': 'Only customers can place orders'}, status=status.HTTP_403_FORBIDDEN)
        
        try:
            customer = Customer.objects.get(user=request.user)
        except Customer.DoesNotExist:
            return Response({'error': 'Customer profile not found'}, status=status.HTTP_400_BAD_REQUEST)
        
        data = request.data.copy()
        data['customer'] = customer.id
        
        serializer = OrderCreateSerializer(data=data, context={'request': request})
        if serializer.is_valid():
            order = serializer.save()
            return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class OrderDetailView(APIView):
    permission_classes = [IsAuthenticated]
    
    def get(self, request, pk):
        order = get_object_or_404(Order, pk=pk)
        role_name = request.user.role.role_name if request.user.role else None
        
        if role_name in ['store_owner', 'staff']:
            if order.tenant != request.user.tenant:
                return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)
        elif role_name == 'customer':
            if order.customer.user != request.user:
                return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)
        
        serializer = OrderSerializer(order)
        return Response(serializer.data)
    
    def put(self, request, pk):
        role_name = request.user.role.role_name if request.user.role else None
        if role_name not in ['store_owner', 'staff']:
            return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)
        
        order = get_object_or_404(Order, pk=pk, tenant=request.user.tenant)
        serializer = OrderSerializer(order, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class OrderStatusUpdateView(APIView):
    permission_classes = [IsAuthenticated]
    
    def patch(self, request, pk):
        role_name = request.user.role.role_name if request.user.role else None
        if role_name not in ['store_owner', 'staff']:
            return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)
        
        order = get_object_or_404(Order, pk=pk, tenant=request.user.tenant)
        new_status = request.data.get('status')
        
        if new_status not in dict(Order.STATUS_CHOICES):
            return Response({'error': 'Invalid status'}, status=status.HTTP_400_BAD_REQUEST)
        
        order.status = new_status
        order.save()
        
        return Response(OrderSerializer(order).data)