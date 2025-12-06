from rest_framework import serializers
from .models import User, Tenant, Role, Product, Customer, Order, OrderItem, Permission
from django.contrib.auth.password_validation import validate_password
from django.db import transaction


class TenantSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tenant
        fields = ['id', 'store_name', 'domain', 'subdomain', 'contact_email', 
                  'contact_phone', 'is_active', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']



class UserRegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=True, validators=[validate_password])
    password2 = serializers.CharField(write_only=True, required=True)
    tenant_id = serializers.IntegerField(write_only=True, required=False)
    role_name = serializers.CharField(write_only=True, required=True)
    
    class Meta:
        model = User
        fields = ['email', 'name', 'mobile_number', 'password', 'password2', 
                  'tenant_id', 'role_name']
    
    def validate(self, attrs):
        if attrs['password'] != attrs['password2']:
            raise serializers.ValidationError({"password": "Password fields didn't match."})
        
        role_name = attrs.get('role_name')
        if role_name not in ['store_owner', 'staff', 'customer']:
            raise serializers.ValidationError({"role_name": "Invalid role. Must be 'store_owner', 'staff', or 'customer'."})
        
        if role_name in ['staff', 'customer'] and not attrs.get('tenant_id'):
            raise serializers.ValidationError({"tenant_id": f"{role_name} must provide tenant_id."})
        
        return attrs
    
    @transaction.atomic
    def create(self, validated_data):
        validated_data.pop('password2')
        role_name = validated_data.pop('role_name')
        tenant_id = validated_data.pop('tenant_id', None)
        

        role, _ = Role.objects.get_or_create(role_name=role_name)
        if role_name == 'store_owner' and not tenant_id:
            raise serializers.ValidationError({"tenant_id": "Store owner must provide tenant_id or create tenant first."})
        
        if tenant_id:
            try:
                tenant = Tenant.objects.get(id=tenant_id, is_active=True)
            except Tenant.DoesNotExist:
                raise serializers.ValidationError({"tenant_id": "Invalid tenant_id."})
        else:
            tenant = None

        user = User.objects.create_user(
            email=validated_data['email'],
            password=validated_data['password'],
            name=validated_data['name'],
            mobile_number=validated_data.get('mobile_number', ''),
            tenant=tenant,
            role=role
        )
        
        if role_name == 'customer':
            Customer.objects.create(
                tenant=tenant,
                user=user,
                address='',
                city='',
                state='',
                pin_code='',
                country=''
            )
        
        return user


class UserSerializer(serializers.ModelSerializer):
    tenant_name = serializers.CharField(source='tenant.store_name', read_only=True)
    role_name = serializers.CharField(source='role.role_name', read_only=True)
    
    class Meta:
        model = User
        fields = ['id', 'email', 'name', 'mobile_number', 'is_active', 
                  'tenant', 'tenant_name', 'role', 'role_name', 'created_at']
        read_only_fields = ['id', 'created_at']


class UserLoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)


class ProductSerializer(serializers.ModelSerializer):
    tenant_name = serializers.CharField(source='tenant.store_name', read_only=True)
    assigned_staff_details = UserSerializer(source='assigned_staff', many=True, read_only=True)
    assigned_staff_ids = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.all(),
        many=True,
        write_only=True,
        required=False,
        source='assigned_staff'
    )
    
    class Meta:
        model = Product
        fields = ['id', 'tenant', 'tenant_name', 'name', 'description', 'price', 
                  'stock', 'sku', 'is_active', 'is_in_stock', 'assigned_staff_details',
                  'assigned_staff_ids', 'created_at', 'updated_at']
        read_only_fields = ['id', 'tenant', 'created_at', 'updated_at', 'is_in_stock']


class CustomerSerializer(serializers.ModelSerializer):
    user_details = UserSerializer(source='user', read_only=True)
    tenant_name = serializers.CharField(source='tenant.store_name', read_only=True)
    
    class Meta:
        model = Customer
        fields = ['id', 'tenant', 'tenant_name', 'user', 'user_details', 'address', 
                  'city', 'state', 'pin_code', 'country', 'full_address', 'created_at']
        read_only_fields = ['id', 'tenant', 'user', 'full_address', 'created_at']


class OrderItemSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)
    product_sku = serializers.CharField(source='product.sku', read_only=True)
    
    class Meta:
        model = OrderItem
        fields = ['id', 'product', 'product_name', 'product_sku', 'quantity', 
                  'price', 'subtotal', 'created_at']
        read_only_fields = ['id', 'subtotal', 'created_at']


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    customer_name = serializers.CharField(source='customer.user.name', read_only=True)
    customer_email = serializers.CharField(source='customer.user.email', read_only=True)
    assigned_staff_name = serializers.CharField(source='assigned_staff.name', read_only=True)
    tenant_name = serializers.CharField(source='tenant.store_name', read_only=True)
    
    class Meta:
        model = Order
        fields = ['id', 'tenant', 'tenant_name', 'order_number', 'customer', 
                  'customer_name', 'customer_email', 'status', 'total_amount', 
                  'notes', 'assigned_staff', 'assigned_staff_name', 'items', 
                  'is_completed', 'item_count', 'created_at', 'updated_at']
        read_only_fields = ['id', 'tenant', 'order_number', 'is_completed', 
                           'item_count', 'created_at', 'updated_at']


class OrderCreateSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True)
    
    class Meta:
        model = Order
        fields = ['customer', 'status', 'notes', 'items']
    
    def validate(self, attrs):
        items = attrs.get('items', [])
        if not items:
            raise serializers.ValidationError({"items": "Order must have at least one item."})
        
        tenant = self.context['request'].user.tenant
        for item in items:
            product = item['product']
            if product.tenant != tenant:
                raise serializers.ValidationError({"items": f"Product {product.name} does not belong to your store."})
            if product.stock < item['quantity']:
                raise serializers.ValidationError({"items": f"Insufficient stock for {product.name}. Available: {product.stock}"})
        
        return attrs
    
    @transaction.atomic
    def create(self, validated_data):
        items_data = validated_data.pop('items')
        user = self.context['request'].user
        import uuid
        order_number = f"ORD-{uuid.uuid4().hex[:8].upper()}"
        total_amount = sum(item['quantity'] * item['product'].price for item in items_data)
        
        order = Order.objects.create(
            tenant=user.tenant,
            order_number=order_number,
            total_amount=total_amount,
            **validated_data
        )
        
        for item_data in items_data:
            product = item_data['product']
            quantity = item_data['quantity']
            
            OrderItem.objects.create(
                order=order,
                product=product,
                quantity=quantity,
                price=product.price
            )
            
            product.stock -= quantity
            product.save()
        
        return order


class PermissionSerializer(serializers.ModelSerializer):
    role_name = serializers.CharField(source='role.role_name', read_only=True)
    menu_name = serializers.CharField(source='menu_page.menu_name', read_only=True)
    action_name = serializers.CharField(source='action.action_name', read_only=True)
    
    class Meta:
        model = Permission
        fields = ['id', 'role', 'role_name', 'menu_page', 'menu_name', 
                  'action', 'action_name', 'allowed']